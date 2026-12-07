#!/usr/bin/env python3
"""Read-only acceptance of the production build; Python standard library only.

Run after pnpm build. This checks initial HTML, source data, links and asset bytes,
not browser layout, interaction behavior, image semantics or published hosting.
"""
from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass, field
import fnmatch
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import struct
import sys
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / '.vitepress/dist'
DOMAIN = 'https://litbuyspreadsheetbest.com'
SITE_NAME = 'Litbuy Spreadsheet Best'
PRODUCT_HOST = 'productsite-8wf.pages.dev'
DISCORD = 'https://discord.gg/jtc399kUQV'
ROUTES = frozenset({'/', '/guides/carry-shape', '/guides/layers-with-tradeoffs',
                    '/guides/when-to-walk-away', '/our-method', '/about', '/privacy-policy'})
CAMPAIGNS = frozenset({'nav', 'hero', 'compare', 'category', 'guide', 'method',
                       'footer_cta', 'footer_category', 'footer_brand'})
INTERNAL_DOCS = {'README', 'plan', 'TODO', 'research', 'research-notes', 'ASSET-SOURCES'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
        'meta', 'param', 'source', 'track', 'wbr'}
BLOCK = {'article', 'aside', 'blockquote', 'br', 'dd', 'details', 'div', 'dt',
         'figcaption', 'figure', 'footer', 'h1', 'h2', 'h3', 'h4', 'header',
         'li', 'main', 'nav', 'ol', 'p', 'section', 'summary', 'ul'}
ASSET_SUFFIXES = {'.css', '.js', '.mjs', '.json', '.xml', '.txt', '.md', '.svg',
                  '.png', '.webp', '.jpg', '.jpeg', '.ico', '.woff', '.woff2'}
ERRORS = (AssertionError, OSError, ValueError, KeyError, TypeError, AttributeError,
          ET.ParseError, struct.error, zlib.error, SyntaxError)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def normalized(value):
    return ' '.join(str(value).translate(str.maketrans('', '', '\u200b\u200c\u200d\ufeff')).split())


@dataclass(eq=False)
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    parent: Element | None = None

    def walk(self, tag=None):
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.walk(tag)

    def has_class(self, name):
        return name in (self.attrs.get('class') or '').split()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def text(self, include_noscript=False, raw=False):
        if not raw:
            if self.tag in {'script', 'style', 'template'} or (self.tag == 'noscript' and not include_noscript):
                return ''
            if self.has_class('header-anchor') or 'hidden' in self.attrs or self.attrs.get('aria-hidden') == 'true':
                return ''
            if re.search(r'display\s*:\s*none|visibility\s*:\s*hidden', self.attrs.get('style') or '', re.I):
                return ''
        parts = []
        for child in self.children:
            text = child if isinstance(child, str) else child.text(include_noscript, raw)
            parts.append(' ' + text + ' ' if isinstance(child, Element) and child.tag in BLOCK else text)
        return ''.join(parts)


class Document(HTMLParser):
    def __init__(self, html, label='<HTML>'):
        super().__init__(convert_charrefs=True)
        self.label, self.root = label, Element('document')
        self.stack = [self.root]
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        require(len(attrs) == len({k for k, _ in attrs}), f'{self.label}: duplicate attributes on {tag}')
        node = Element(tag, dict(attrs), parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def all(self, tag=None):
        return list(self.root.walk(tag))

    def one(self, tag=None, **attrs):
        nodes = [n for n in self.all(tag) if all(n.attrs.get(k.replace('_', '-')) == v for k, v in attrs.items())]
        require(len(nodes) == 1, f'{self.label}: expected one {tag or "element"} {attrs}, got {len(nodes)}')
        return nodes[0]

    def by_class(self, name):
        return [n for n in self.all() if n.has_class(name)]


def one_class(doc, name):
    nodes = doc.by_class(name)
    require(len(nodes) == 1, f'{doc.label}: expected one .{name}, got {len(nodes)}')
    return nodes[0]


def word_count(node):
    return len(re.findall(r"\b\w+(?:[’'-]\w+)*\b", node.text()))


def output_path(route):
    return DIST / ('index.html' if route == '/' else route.lstrip('/') + '.html')


def forbidden_path(path):
    for part in unquote(path).strip('/').split('/'):
        lower = part.casefold()
        if lower in {'scripts', '.vitepress', '.git', 'node_modules'}:
            return True
        if any(lower == stem.casefold() or lower.startswith(stem.casefold() + '.') for stem in INTERNAL_DOCS):
            return True
    return False


def read_export(path, name):
    """Parse a data-only JS export, never eval/execute JS or require Node.

    Supports quoted strings, object identifier keys, arrays, booleans, null and
    numbers with trailing commas. Expressions/functions fail closed.
    """
    text = path.read_text(encoding='utf-8')
    match = re.search(r'\bexport\s+const\s+' + re.escape(name) + r'\s*=\s*', text)
    require(match is not None, f'{path.name}: missing data export {name}')
    position = match.end()

    def token():
        nonlocal position
        pattern = r'''\s*(?:((?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'))|([A-Za-z_$][\w$]*)|(-?\d+(?:\.\d+)?)|([\[\]{},:;]))'''
        item = re.match(pattern, text[position:])
        if item is None:
            raise AssertionError(f'{path.name}: unsupported literal near {text[position:position + 45]!r}')
        position += item.end()
        return next(group for group in item.groups() if group is not None)

    current = token()

    def advance():
        nonlocal current
        current = token()

    def value():
        start = current
        if start in {'[', '{'}:
            closing = ']' if start == '[' else '}'
            array, mapping = [], {}
            advance()
            while current != closing:
                if start == '{':
                    key = ast.literal_eval(current) if current.startswith(('"', "'")) else current
                    require(isinstance(key, str) and key not in mapping, f'{path.name}: duplicate/invalid data key')
                    advance()
                    require(current == ':', f'{path.name}: expected object colon')
                    advance()
                    mapping[key] = value()
                else:
                    array.append(value())
                if current == closing:
                    break
                require(current == ',', f'{path.name}: expected literal comma')
                advance()
            advance()
            return mapping if start == '{' else array
        if start.startswith(('"', "'")):
            result = ast.literal_eval(start)
        elif start in {'true', 'false', 'null'}:
            result = {'true': True, 'false': False, 'null': None}[start]
        else:
            require(re.fullmatch(r'-?\d+(?:\.\d+)?', start), f'{path.name}: executable/nonliteral data {start!r}')
            result = json.loads(start)
        advance()
        return result

    result = value()
    require(current == ';', f'{path.name}: export {name} must end with a semicolon')
    return result


def frontmatter(path):
    text = path.read_text(encoding='utf-8')
    match = re.match(r'\A---\s*\n(.*?)\n---(?:\s*\n|$)', text, re.S)
    if match is None:
        raise AssertionError(f'{path.name}: missing frontmatter')
    fields = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, colon, val = line.partition(':')
        require(colon and key.strip() not in fields, f'{path.name}: invalid/duplicate frontmatter')
        val = val.strip()
        fields[key.strip()] = ast.literal_eval(val) if val.startswith(('"', "'")) else val
    require(all(normalized(fields.get(k, '')) for k in ('title', 'description')), f'{path.name}: missing title/description')
    return fields


def source_checks():
    config = (ROOT / '.vitepress/config.mjs').read_text(encoding='utf-8')
    match = re.search(r'srcExclude\s*:\s*\[([^\]]*)\]', config, re.S)
    if match is None:
        raise AssertionError('Config needs explicit srcExclude for non-page documents')
    excludes = re.findall(r'''["']([^"']+)["']''', match.group(1))
    for stem in INTERNAL_DOCS - {'research'}:
        require(any(fnmatch.fnmatchcase(stem + '.md', p) for p in excludes), f'Config does not exclude {stem}.md')
    require(any(fnmatch.fnmatchcase('scripts/check_site.py', p) for p in excludes), 'Config does not exclude scripts/**')
    sources = {}
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in {'node_modules', 'public', 'scripts'}]
        for filename in files:
            if not filename.endswith('.md'):
                continue
            path = Path(folder) / filename
            relative = path.relative_to(ROOT).as_posix()
            if any(fnmatch.fnmatchcase(relative, p) for p in excludes):
                continue
            route = '/' if relative == 'index.md' else '/' + re.sub(r'(?:/index)?\.md$', '', relative).rstrip('/')
            require(route not in sources, f'Duplicate source route {route}')
            sources[route] = frontmatter(path)
    require(set(sources) == ROUTES, f'Source routes differ: {sorted(set(sources) ^ ROUTES)}')
    return sources


def read_redirects():
    expected = {'/index.html': '/'}
    expected.update({r + suffix: r for r in ROUTES - {'/'} for suffix in ('/', '.html')})
    mappings = {}
    for line in (ROOT / 'public/_redirects').read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        require(len(parts) == 3, f'_redirects needs explicit source target status: {line}')
        alias, target, status = parts
        require(alias not in mappings and expected.get(alias) == target and status == '301', f'Unexpected/duplicate redirect: {line}')
        mappings[alias] = (target, int(status))
    require(set(mappings) == set(expected), f'Missing canonical aliases: {sorted(set(expected) - set(mappings))}')
    return mappings


class Project:
    def __init__(self):
        require(DIST.is_dir(), 'Missing .vitepress/dist; run pnpm build first')
        self.routes, self.sources, self.redirects = ROUTES, source_checks(), read_redirects()
        self.manifest = json.loads((ROOT / 'public/manus-routes.json').read_text(encoding='utf-8'))
        require(isinstance(self.manifest, dict) and set(self.manifest) == {'routes'}, 'Manifest needs routes only')
        entries = self.manifest['routes']
        require(isinstance(entries, list) and len(entries) == len(ROUTES), 'Manifest route count differs')
        require(all(isinstance(e, dict) and set(e) == {'path', 'title'} and isinstance(e['path'], str) and isinstance(e['title'], str) and len(normalized(e['title'])) >= 3 for e in entries), 'Manifest entries need meaningful path/title only')
        require({e['path'] for e in entries} == ROUTES, 'Manifest route set differs')
        self.html = {r: output_path(r).read_text(encoding='utf-8') for r in sorted(ROUTES)}
        self.docs = {r: Document(html, r) for r, html in self.html.items()}
        self.not_found = Document((DIST / '404.html').read_text(encoding='utf-8'), '/404.html')
        theme = ROOT / '.vitepress/theme'
        self.data = {key: read_export(theme / 'catalog-data.js', key) for key in ('categories', 'brands', 'discord', 'productRel')}
        self.data.update({key: read_export(theme / 'site-data.js', key) for key in ('domain', 'siteName', 'faq')})


def check_ids(doc):
    ids = [n.attrs['id'] for n in doc.all() if 'id' in n.attrs]
    require(all(isinstance(i, str) and i.strip() for i in ids) and len(ids) == len(set(ids)), f'{doc.label}: empty/duplicate IDs')
    for node in doc.all():
        for attr in ('aria-labelledby', 'aria-describedby', 'aria-controls', 'for'):
            for target in (node.attrs.get(attr) or '').split():
                require(target in ids, f'{doc.label}: broken {attr} reference {target}')


def content_checks(doc, route, source):
    brand = one_class(doc, 'site-brand')
    # Adjacent block spans may have no whitespace in serialized SSR HTML.
    letters = lambda text: re.sub(r'[^a-z0-9]', '', text.casefold())
    require(brand.tag == 'a' and brand.attrs.get('href') == '/' and letters(brand.text()) == letters(SITE_NAME), f'{route}: header must show the complete site name')
    require(brand.attrs.get('aria-label') == SITE_NAME + ' home', f'{route}: incorrect accessible home identity')
    marks = list(brand.walk('img'))
    require(len(marks) == 1 and SITE_NAME in (marks[0].attrs.get('alt') or '') and 'independent' in marks[0].attrs['alt'].lower(), f'{route}: mark needs independent-site alt')
    main = doc.one('main')
    h1 = doc.one('h1')
    require(h1 in list(main.walk()) and normalized(h1.text()), f'{route}: meaningful H1 must be inside main')
    content = main if route == '/' else one_class(doc, 'article-body')
    minimum = 450 if route == '/' else 350 if route.startswith('/guides/') else 150
    require(word_count(content) >= minimum, f'{route}: {word_count(content)} SSR words; need {minimum}, excluding shared chrome')
    require(len([n for n in content.walk('h2') if len(normalized(n.text()).split()) >= 2]) >= 2, f'{route}: needs useful H2 sections')
    for level in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
        require(all(normalized(h.text()) for h in doc.all(level)), f'{route}: empty {level}')
    if route == '/':
        require(SITE_NAME == normalized(h1.text()), 'Homepage H1 must prominently identify the full repository-related site name')
        workbench = one_class(doc, 'compare-workbench')
        options = [n for n in workbench.walk() if n.has_class('comparison-option')]
        require(len(options) == 3, 'Initial HTML must contain three comparison archetypes')
        require('template' in workbench.text().lower() and re.search(r'not (?:tested|actual|live)', workbench.text(), re.I), 'Comparison must distinguish archetypes from real/tested products')
        for option in options:
            require(word_count(option) >= 65 and len(list(option.walk('dd'))) >= 3, 'Initial comparison option lacks actual explanation/check/avoid copy')
            require(not list(option.walk('img')), 'Archetypes must not masquerade as product image listings')
    else:
        require(normalized(h1.text()) == normalized(source['title']), f'{route}: H1 differs from source')
    require(not re.search(r'\blorem ipsum\b|coming soon|placeholder image|insert content here', doc.root.text(), re.I), f'{route}: placeholder content')
    check_ids(doc)


def meta_value(doc, key, prop=False):
    value = doc.one('meta', **({'property': key} if prop else {'name': key})).attrs.get('content')
    require(isinstance(value, str) and normalized(value), f'{doc.label}: empty {key}')
    return value


def metadata_checks(project):
    unique = {key: [] for key in ('title', 'description', 'canonical', 'og:title', 'og:description', 'og:url', 'twitter:title', 'twitter:description')}
    for route, doc in project.docs.items():
        title, desc = normalized(doc.one('title').text()), meta_value(doc, 'description')
        canonical = doc.one('link', rel='canonical').attrs.get('href')
        require(title == project.sources[route]['title'] and desc == project.sources[route]['description'], f'{route}: metadata differs from source')
        require(len(desc.split()) >= 12 and canonical == DOMAIN + route, f'{route}: description/canonical invalid')
        for key, expected, prop in [('og:title', title, True), ('og:description', desc, True), ('og:url', canonical, True), ('twitter:title', title, False), ('twitter:description', desc, False)]:
            require(meta_value(doc, key, prop) == expected, f'{route}: wrong {key}')
            unique[key].append(expected)
        for key, value in [('title', title), ('description', desc), ('canonical', canonical)]:
            unique[key].append(value)
        require(meta_value(doc, 'og:site_name', True) == SITE_NAME, f'{route}: wrong OG identity')
        require(meta_value(doc, 'og:type', True) == ('website' if route == '/' else 'article'), f'{route}: wrong OG type')
        image = meta_value(doc, 'og:image', True)
        require(image == meta_value(doc, 'twitter:image') and image.startswith(DOMAIN + '/'), f'{route}: social image must be a real local asset')
        require(len(meta_value(doc, 'og:image:alt', True).split()) >= 4 and meta_value(doc, 'twitter:card') in {'summary', 'summary_large_image'}, f'{route}: social image alt/card invalid')
        require(doc.one('html').attrs.get('lang', '').lower().startswith('en') and doc.one('meta', name='viewport').attrs.get('content'), f'{route}: missing language/viewport')
        require(all('noindex' not in (n.attrs.get('content') or '').lower() for n in doc.all('meta') if (n.attrs.get('name') or '').lower() in {'robots', 'googlebot'}), f'{route}: content is noindex')
    for key, values in unique.items():
        require(len(set(values)) == len(ROUTES), f'Per-page {key} values must be unique')
    require(unique['title'][0] == SITE_NAME + ' 2027 — Sneakers, Hoodies & Bags', 'Wrong repository-related long-tail homepage title')


def schema_objects(doc):
    def flatten(value):
        if isinstance(value, dict):
            if '@type' in value:
                yield value
            for child in value.values():
                yield from flatten(child)
        elif isinstance(value, list):
            for child in value:
                yield from flatten(child)
    return [obj for script in doc.all('script') if script.attrs.get('type') == 'application/ld+json' for obj in flatten(json.loads(script.text(raw=True)))]


def schema_checks(project):
    expected = [(normalized(x['question']), normalized(x['answer'])) for x in project.data['faq']]
    require(len(expected) == len({q for q, _ in expected}) == 6 and all(q and a for q, a in expected), 'site-data.js needs six distinct FAQs')
    home = project.docs['/']
    visible = []
    for detail in one_class(home, 'faq-list').walk('details'):
        summary = list(detail.walk('summary'))
        answers = [n for n in detail.children if isinstance(n, Element) and n.tag != 'summary']
        require(len(summary) == 1 and answers, 'FAQ needs visible summary/answer')
        require(all('hidden' not in n.attrs and not re.search(r'display\s*:\s*none', n.attrs.get('style') or '', re.I) for n in detail.walk()), 'FAQ cannot be a hidden schema-only copy')
        visible.append((normalized(summary[0].text()), normalized(' '.join(n.text() for n in answers))))
    require(visible == expected, 'Visible FAQ differs from site-data.js')
    for route, doc in project.docs.items():
        objects = schema_objects(doc)
        require(not any(set(str(o.get('@type')).split()) & {'Product', 'Rating', 'AggregateRating'} for o in objects), f'{route}: fabricated product/rating schema')
        faqs = [o for o in objects if o.get('@type') == 'FAQPage']
        if route == '/':
            require(len(faqs) == 1, 'Home needs one FAQPage schema')
            actual = []
            for entity in faqs[0].get('mainEntity', []):
                answer = entity.get('acceptedAnswer', {})
                require(entity.get('@type') == 'Question' and answer.get('@type') == 'Answer', 'Invalid FAQ types')
                actual.append((normalized(entity.get('name', '')), normalized(Document(answer.get('text', '')).root.text())))
            require(actual == visible, 'FAQ schema differs from visible pairs')
        else:
            require(not faqs, f'{route}: copied home FAQ schema')
            crumbs = [o for o in objects if o.get('@type') == 'BreadcrumbList']
            require(len(crumbs) == 1, f'{route}: needs one breadcrumb schema')
            items = crumbs[0].get('itemListElement', [])
            require([(i.get('@type'), i.get('position'), i.get('name'), i.get('item')) for i in items] == [('ListItem', 1, SITE_NAME, DOMAIN + '/'), ('ListItem', 2, project.sources[route]['title'], DOMAIN + route)], f'{route}: wrong breadcrumb path/title')
            nav = one_class(doc, 'breadcrumbs')
            require(any(a.attrs.get('href') == '/' for a in nav.walk('a')) and project.sources[route]['title'] in normalized(nav.text()), f'{route}: visible breadcrumb mismatch')


def check_404_document(doc):
    require(any('noindex' in (n.attrs.get('content') or '').lower().split(',')[0].split() for n in doc.all('meta') if n.attrs.get('name') == 'robots'), '404 needs robots noindex')
    require(not [n for n in doc.all('link') if 'canonical' in (n.attrs.get('rel') or '').split()], '404 must not fabricate a canonical content route')
    require(not [n for n in doc.all('meta') if n.attrs.get('property') == 'og:url'], '404 must not fabricate an OG page URL')
    fallback = doc.one('noscript')
    text = normalized(fallback.text(include_noscript=True))
    require(len(text.split()) >= 15 and re.search(r'not found|no page|does not exist|no .*guide|no .*comparison', text, re.I), '404 needs a meaningful no-JS missing-page explanation')
    require(len(list(fallback.walk('h1'))) == 1 and any(a.attrs.get('href') == '/' and normalized(a.text()) for a in fallback.walk('a')), '404 no-JS fallback needs heading/home link')
    check_ids(doc)


def sitemap_checks(project):
    expected = {output_path(r).relative_to(DIST).as_posix() for r in ROUTES} | {'404.html'}
    actual = {p.relative_to(DIST).as_posix() for p in DIST.rglob('*.html')}
    require(actual == expected, f'Built HTML route set differs: {sorted(actual ^ expected)}')
    for path in DIST.rglob('*'):
        relative = path.relative_to(DIST).as_posix()
        require(not forbidden_path(relative), f'Internal document leaked: {relative}')
        if path.is_file():
            require(path.stat().st_size > 0 or relative == 'vp-icons.css', f'Empty output asset: {relative}')
            require(path.suffix not in {'.py', '.vue', '.map'} and (path.suffix != '.md' or relative.startswith('fonts/')), f'Source artifact leaked: {relative}')
    root = ET.parse(DIST / 'sitemap.xml').getroot()
    urls = [n.text for n in root.iter() if n.tag.rsplit('}', 1)[-1] == 'loc']
    require(root.tag.rsplit('}', 1)[-1] == 'urlset' and len(urls) == len(set(urls)) == len(ROUTES) and set(urls) == {DOMAIN + r for r in ROUTES}, 'Sitemap differs from exact canonical route set')
    require(json.loads((DIST / 'manus-routes.json').read_text(encoding='utf-8')) == project.manifest, 'Built manifest differs from public source')
    robots = (DIST / 'robots.txt').read_text(encoding='utf-8')
    require(re.search(r'^User-agent:\s*\*\s*$', robots, re.M | re.I) and re.search(r'^Allow:\s*/\s*$', robots, re.M | re.I) and not re.search(r'^Disallow:\s*/\s*$', robots, re.M | re.I), 'robots.txt must allow public content')
    require(re.findall(r'^Sitemap:\s*(\S+)\s*$', robots, re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'Wrong robots sitemap')
    for name in ('_redirects', '_headers', 'robots.txt', 'manus-routes.json'):
        require((DIST / name).read_bytes() == (ROOT / 'public' / name).read_bytes(), f'Built {name} differs from public')


def local_url(value, base='/'):
    parts = urlsplit(urljoin(DOMAIN + base, value))
    return parts if parts.scheme == 'https' and parts.netloc == urlsplit(DOMAIN).netloc else None


def local_file(path):
    decoded = unquote(path)
    require(decoded.startswith('/') and '\\' not in decoded and '\x00' not in decoded and '..' not in decoded.split('/'), f'Unsafe local path {path!r}')
    file = (DIST / decoded.lstrip('/')).resolve()
    require(file.is_relative_to(DIST.resolve()) and file.is_file() and not forbidden_path(decoded), f'Missing/forbidden asset {path}')
    require(file.stat().st_size > 0 or file == (DIST / 'vp-icons.css').resolve(), f'Empty asset {path}')
    return file


def webp_dimensions(data, label):
    require(len(data) > 32 and data[:4] == b'RIFF' and data[8:12] == b'WEBP' and int.from_bytes(data[4:8], 'little') + 8 == len(data), f'{label}: invalid/truncated WebP')
    offset, dimensions, frames = 12, None, 0
    while offset + 8 <= len(data):
        kind, size = data[offset:offset + 4], int.from_bytes(data[offset + 4:offset + 8], 'little')
        payload = data[offset + 8:offset + 8 + size]
        require(size and len(payload) == size, f'{label}: truncated WebP chunk')
        if kind == b'VP8X':
            require(size == 10, f'{label}: invalid WebP extended header')
            dimensions = (int.from_bytes(payload[4:7], 'little') + 1, int.from_bytes(payload[7:10], 'little') + 1)
        elif kind in {b'VP8 ', b'VP8L'}:
            if kind == b'VP8 ':
                require(size >= 10 and payload[3:6] == b'\x9d\x01\x2a', f'{label}: invalid WebP frame')
                frame = tuple(v & 0x3fff for v in struct.unpack('<HH', payload[6:10]))
            else:
                require(size >= 5 and payload[0] == 0x2f, f'{label}: invalid lossless WebP')
                bits = int.from_bytes(payload[1:5], 'little')
                frame = ((bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1)
            require(dimensions is None or dimensions == frame, f'{label}: inconsistent WebP dimensions')
            dimensions, frames = frame, frames + 1
        offset += 8 + size + (size & 1)
    require(offset == len(data) and frames == 1 and dimensions and all(dimensions), f'{label}: incomplete/nonstatic WebP')
    return dimensions


def validate_bytes(path):
    data, suffix = path.read_bytes(), path.suffix.lower()
    if not data and path.resolve() == (DIST / 'vp-icons.css').resolve():
        return
    require(data, f'Empty asset {path.name}')
    if suffix == '.webp':
        webp_dimensions(data, path.name)
    elif suffix == '.png':
        require(data[:8] == b'\x89PNG\r\n\x1a\n', f'{path.name}: invalid PNG')
        offset, chunks, compressed = 8, [], []
        while offset + 12 <= len(data):
            size = int.from_bytes(data[offset:offset + 4], 'big')
            kind, end = data[offset + 4:offset + 8], offset + 8 + size
            require(end + 4 <= len(data) and zlib.crc32(data[offset + 4:end]) & 0xffffffff == int.from_bytes(data[end:end + 4], 'big'), f'{path.name}: truncated PNG/CRC mismatch')
            chunks.append(kind)
            if kind == b'IHDR':
                require(size == 13 and all(struct.unpack('>II', data[offset + 8:offset + 16])), f'{path.name}: invalid PNG dimensions')
            if kind == b'IDAT':
                compressed.append(data[offset + 8:end])
            offset = end + 4
        require(chunks and chunks[0] == b'IHDR' and chunks[-1] == b'IEND' and offset == len(data) and compressed and zlib.decompress(b''.join(compressed)), f'{path.name}: incomplete/empty PNG')
    elif suffix == '.svg':
        root = ET.fromstring(data)
        require(root.tag.rsplit('}', 1)[-1] == 'svg' and root.get('viewBox') and list(root), f'{path.name}: invalid/empty SVG')
        ids = {n.get('id') for n in root.iter() if n.get('id')}
        for node in root.iter():
            require(node.tag.rsplit('}', 1)[-1] not in {'script', 'foreignObject'}, f'{path.name}: executable SVG')
            for key, value in node.attrib.items():
                if key.rsplit('}', 1)[-1] in {'href', 'src'}:
                    require(value.startswith('data:') or (value.startswith('#') and unquote(value[1:]) in ids), f'{path.name}: missing/nonlocal SVG reference {value}')
    elif suffix in {'.woff', '.woff2'}:
        require(len(data) >= 48 and data[:4] == (b'wOF2' if suffix == '.woff2' else b'wOFF') and int.from_bytes(data[8:12], 'big') == len(data), f'{path.name}: invalid/truncated webfont')
    elif suffix == '.json':
        json.loads(data)
    elif suffix == '.xml':
        ET.fromstring(data)
    elif suffix in {'.css', '.js', '.mjs', '.md', '.txt'}:
        data.decode('utf-8')


def css_references(text):
    for match in re.finditer(r'''url\(\s*(?:"([^"]*)"|'([^']*)'|([^\s)]+))\s*\)''', text, re.I):
        yield next(group for group in match.groups() if group is not None).strip()
    yield from re.findall(r'''@import\s+["']([^"']+)["']''', text, re.I)


def resource_references(doc):
    for node in doc.all():
        for attr in ('src', 'poster'):
            if node.attrs.get(attr):
                yield node.attrs[attr]
        if node.tag == 'link' and set((node.attrs.get('rel') or '').split()) & {'stylesheet', 'icon', 'apple-touch-icon', 'preload', 'modulepreload', 'prefetch', 'manifest'}:
            yield node.attrs.get('href') or ''
        if node.attrs.get('srcset'):
            yield from (c.strip().split()[0] for c in node.attrs['srcset'].split(',') if c.strip())
        if node.tag == 'meta' and (node.attrs.get('property') == 'og:image' or node.attrs.get('name') == 'twitter:image'):
            yield node.attrs.get('content') or ''
        yield from css_references(node.attrs.get('style') or '')
        if node.tag == 'style':
            yield from css_references(node.text(raw=True))


def links_and_resources(project):
    resources, anchors = set(), 0

    def add(value, base):
        require(isinstance(value, str) and value.strip(), f'{base}: empty resource URL')
        if value.startswith(('data:', '#')):
            return
        parts = local_url(value, base)
        if parts is None:
            raise AssertionError(f'{base}: remote/insecure resource {value!r}')
        path = unquote(parts.path)
        require(Path(path).suffix.lower() in ASSET_SUFFIXES, f'{base}: unsupported resource {value!r}')
        local_file(path)
        resources.add(path)

    for route, doc in list(project.docs.items()) + [('/404.html', project.not_found)]:
        for anchor in doc.all('a'):
            href = anchor.attrs.get('href')
            require(isinstance(href, str) and href.strip(), f'{route}: anchor lacks destination')
            require(normalized(anchor.text()) or any(n.attrs.get('alt') for n in anchor.walk('img')) or normalized(anchor.attrs.get('aria-label') or ''), f'{route}: unnamed anchor {href}')
            parts = local_url(href, route)
            if parts is None:
                require(urlsplit(href).scheme in {'https', 'mailto', 'tel'}, f'{route}: unsafe/insecure link {href}')
                if anchor.attrs.get('target') == '_blank':
                    require({'noopener', 'noreferrer'} <= set((anchor.attrs.get('rel') or '').split()), f'{route}: unsafe external window')
                continue
            anchors += 1
            path = project.redirects.get(unquote(parts.path), (unquote(parts.path),))[0]
            require(not forbidden_path(path), f'{route}: internal-doc link {href}')
            if path in project.docs:
                if parts.fragment:
                    require(any(n.attrs.get('id') == unquote(parts.fragment) or n.attrs.get('name') == unquote(parts.fragment) for n in project.docs[path].all()), f'{route}: broken anchor {href}')
            else:
                require(Path(path).suffix.lower() in ASSET_SUFFIXES, f'{route}: unresolved route {href}')
                asset = local_file(path)
                resources.add(path)
                if parts.fragment:
                    require(asset.suffix == '.svg' and unquote(parts.fragment) in {n.get('id') for n in ET.parse(asset).iter()}, f'{route}: broken asset fragment {href}')
        for value in resource_references(doc):
            add(value, route)
        for image in doc.all('img'):
            alt = normalized(image.attrs.get('alt') or '')
            require(len(alt.split()) >= 4 and local_url(image.attrs.get('src') or '', route) is not None, f'{route}: image needs descriptive alt and local source')
        for node in doc.all():
            if node.tag in {'use', 'image'}:
                value = node.attrs.get('href') or node.attrs.get('xlink:href')
                if value and value.startswith('#'):
                    require(any(n.attrs.get('id') == unquote(value[1:]) for n in doc.all()), f'{route}: broken inline SVG fragment {value}')
                elif value:
                    add(value, route)
        require(not re.search(r'fonts\.(?:googleapis|gstatic)\.com', project.html.get(route, ''), re.I), f'{route}: remote font request')
    for path in DIST.rglob('*'):
        if path.is_file() and path.suffix != '.html' and path.name not in {'_headers', '_redirects'}:
            resources.add('/' + path.relative_to(DIST).as_posix())
    checked = set()
    while resources - checked:
        value = sorted(resources - checked)[0]
        checked.add(value)
        path = local_file(value)
        validate_bytes(path)
        public = ROOT / 'public' / value.lstrip('/')
        if public.is_file():
            require(path.read_bytes() == public.read_bytes(), f'{value}: differs from source asset')
        if path.suffix in {'.css', '.js', '.mjs'}:
            text = path.read_text(encoding='utf-8')
            require(not re.search(r'fonts\.(?:googleapis|gstatic)\.com', text, re.I), f'{value}: remote font request')
            if path.suffix == '.css':
                for reference in css_references(text):
                    add(reference, value)
            else:
                for reference in re.findall(r'''(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)["']([^"']+)["']''', text):
                    if reference.startswith(('.', '/', 'http:', 'https:')):
                        add(reference, value)
                for reference in re.findall(r'''["'](/?assets/[^"'\s]+\.(?:js|mjs|css|woff2|png|svg|webp))["']''', text):
                    add('/' + reference.lstrip('/'), '/')
    return anchors, resources


def catalog_query(anchor, route, data):
    parts = urlsplit(anchor.attrs.get('href') or '')
    require(parts.scheme == 'https' and parts.netloc == PRODUCT_HOST and parts.path == '/' and not parts.fragment, f'{route}: incorrect ProductSite destination')
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    query = dict(pairs)
    required = {'view': 'styles', 'platform': 'litbuy', 'utm_source': 'litbuy_best_match', 'utm_medium': 'referral'}
    require(len(pairs) == len(query) and all(query.get(k) == v for k, v in required.items()), f'{route}: duplicate/wrong catalog attribution')
    require(set(required) | {'utm_campaign'} <= set(query) <= set(required) | {'utm_campaign', 'category', 'brand'}, f'{route}: unsupported catalog query (no q/search/price/QC filters)')
    require(query['utm_campaign'] in CAMPAIGNS, f'{route}: unsupported campaign {query["utm_campaign"]}')
    for key in ('category', 'brand'):
        require(key not in query or query[key] in {x['value'] for x in data['categories' if key == 'category' else 'brands']}, f'{route}: unsupported {key}')
    require(anchor.attrs.get('target') == '_blank' and set((anchor.attrs.get('rel') or '').split()) == {'nofollow', 'sponsored', 'noopener', 'noreferrer'}, f'{route}: ProductSite target/rel contract differs')
    return query


def catalog_checks(project):
    data, counts = project.data, Counter()
    require(data['domain'] == DOMAIN and data['siteName'] == SITE_NAME and data['discord'] == DISCORD and set(data['productRel'].split()) == {'nofollow', 'sponsored', 'noopener', 'noreferrer'}, 'Incorrect source identity or outgoing-link contract')
    for key in ('categories', 'brands'):
        entries = data[key]
        require(entries and len(entries) == len({x['value'] for x in entries}) == len({x['label'] for x in entries}) and all(normalized(x['label']) and x['value'] for x in entries), f'Invalid/duplicate catalog {key}')
    for route, doc in list(project.docs.items()) + [('/404.html', project.not_found)]:
        discord = []
        for anchor in doc.all('a'):
            href = anchor.attrs.get('href') or ''
            if 'productsite' in urlsplit(href).netloc.lower() or anchor.has_class('catalog-link'):
                counts[catalog_query(anchor, route, data)['utm_campaign']] += 1
            if urlsplit(href).netloc == 'discord.gg':
                discord.append(anchor)
                require(href == DISCORD and anchor.attrs.get('target') == '_blank' and {'noopener', 'noreferrer'} <= set((anchor.attrs.get('rel') or '').split()), f'{route}: wrong/unsafe Discord link')
        if route == '/404.html':
            continue
        require(discord, f'{route}: missing real Discord discussion entry')
        footer = doc.one('footer')
        require(footer.has_class('desk-footer') and SITE_NAME in normalized(footer.text()), f'{route}: footer identity missing')
        for campaign, scope, key, parameter in [('footer_category', doc.one('nav', aria_labelledby='desk-footer-categories'), 'categories', 'category'), ('footer_brand', one_class(doc, 'desk-footer-brand-grid'), 'brands', 'brand')]:
            actual = []
            for anchor in scope.walk('a'):
                query = catalog_query(anchor, route, data)
                require(query['utm_campaign'] == campaign and ('brand' if parameter == 'category' else 'category') not in query, f'{route}: wrong footer group filter/campaign')
                actual.append((normalized(anchor.text()), query.get(parameter)))
            require(actual == [(x['label'], x['value']) for x in data[key]], f'{route}: footer {key} differ from catalog data/order')
        disclosures = one_class(doc, 'desk-footer-disclosures')
        paragraphs = list(disclosures.walk('p'))
        require(len(paragraphs) == 2 and all(12 <= word_count(p) <= 65 for p in paragraphs), f'{route}: needs exactly two short disclosure paragraphs')
        text = normalized(disclosures.text()).lower()
        require(all(term in text for term in ('independent', 'litbuy', 'referral', 'discord', 'support')), f'{route}: incomplete disclosures')
        require([(normalized(a.text()), a.attrs.get('href')) for a in one_class(doc, 'desk-footer-legal').walk('a')] == [('About', '/about'), ('Privacy', '/privacy-policy')], f'{route}: footer legal links differ')
    require({'nav', 'hero', 'compare', 'footer_cta', 'footer_category', 'footer_brand'} <= set(counts), 'Missing required product browsing placements')
    return sum(counts.values())


def artwork_and_fonts(project):
    hero = local_file('/images/choosing-everyday.webp')
    require(webp_dimensions(hero.read_bytes(), hero.name) == (1200, 900), 'Hero must actually be 1200x900')
    images = [n for n in project.docs['/'].all('img') if n.attrs.get('src') == '/images/choosing-everyday.webp']
    require(len(images) == 1 and images[0].attrs.get('width') == '1200' and images[0].attrs.get('height') == '900', 'Home needs one hero with correct intrinsic dimensions')
    figures = [n for n in images[0].ancestors() if n.tag == 'figure']
    require(figures and 'concept' in figures[0].text().lower() and re.search(r'not actual.*(?:product|catalog).*QC', figures[0].text(), re.I), 'Hero needs an honest conceptual/not-product-or-QC caption')
    for value in ('/images/litbuy-best-mark.svg', '/images/litbuy-best-mark.png', '/favicon.png'):
        validate_bytes(local_file(value))
    fonts = list((DIST / 'fonts').glob('*.woff2'))
    require(fonts, 'Missing self-hosted WOFF2 fonts')
    licenses = [p for p in (DIST / 'fonts').iterdir() if p.suffix.lower() in {'.md', '.txt'} and re.search(r'licen[cs]e|ofl', p.name, re.I)]
    for font in fonts:
        validate_bytes(font)
        family = re.sub(r'-?(?:bold|regular|variable)$', '', font.stem)
        family = re.sub(r'[-\d\W_]', '', family.lower())
        matching = [p for p in licenses if family in re.sub(r'[-\d\W_]', '', p.stem.lower())]
        require(matching and any(re.search(r'open font licen[cs]e|permission is hereby granted', p.read_text(encoding='utf-8'), re.I) for p in matching), f'{font.name}: missing corresponding license')


def validate_project(project):
    for route, doc in project.docs.items():
        content_checks(doc, route, project.sources[route])
    metadata_checks(project)
    schema_checks(project)
    check_404_document(project.not_found)
    sitemap_checks(project)
    anchors, resources = links_and_resources(project)
    products = catalog_checks(project)
    artwork_and_fonts(project)
    return anchors, resources, products


def main():
    project = Project()
    anchors, resources, products = validate_project(project)
    print(f'PASS: {len(ROUTES)} substantive SSR routes; unique metadata/canonical/OG/Twitter; six source/visible/schema FAQs and correct inner breadcrumbs.')
    print(f'PASS: exact source/sitemap/manifest routes; excluded internal docs; noindex/no-canonical 404 with no-JS fallback; {anchors} resolving internal links; {products} compliant ProductSite anchors.')
    print(f'PASS: {len(resources)} local assets, actual 1200x900 WebP, SVG/PNG mark/favicon, licensed WOFF2 and CSS/module references; exact footer catalog groups and two disclosures.')
    print('Scope: static/source acceptance only, not browser layout/interactions, image-semantic provenance or published-host verification.')


if __name__ == '__main__':
    try:
        main()
    except ERRORS as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
