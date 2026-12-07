#!/usr/bin/env python3
"""Finite loopback checks of the declared static-serving contract, not deployment.

Known clean routes, explicit public/_redirects aliases and validated assets only;
no SPA fallback, browser, external requests, dependencies or resident server.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import re
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from check_site import (  # noqa: E402
    DIST, DOMAIN, ERRORS, INTERNAL_DOCS, ROUTES, Document, Project,
    check_404_document, forbidden_path, local_file, output_path, require,
    validate_project,
)

MIME = {
    '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.mjs': 'application/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.xml': 'application/xml; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
    '.md': 'text/markdown; charset=utf-8', '.svg': 'image/svg+xml',
    '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg', '.ico': 'image/x-icon',
    '.woff': 'font/woff', '.woff2': 'font/woff2',
}


def content_type(path):
    return MIME.get(path.suffix.lower(), mimetypes.guess_type(path.name)[0] or 'application/octet-stream')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def handler_for(project, resources):
    assets = {path: local_file(path) for path in resources}
    missing = (DIST / '404.html').read_bytes()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        server_version, sys_version = 'LitbuyBestAcceptance/1.0', ''

        def log_message(self, format, *args):
            pass

        def do_GET(self):
            self.respond(False)

        def do_HEAD(self):
            self.respond(True)

        def send_body(self, status, body, mime='text/html; charset=utf-8', head=False, headers=None):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Connection', 'close')
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            if not head:
                self.wfile.write(body)
            self.close_connection = True

        def not_found(self, head):
            self.send_body(404, missing, head=head, headers={'X-Robots-Tag': 'noindex, follow'})

        def respond(self, head):
            try:
                request = urlsplit(self.path)
                path = unquote(request.path, errors='strict')
            except (ValueError, UnicodeError):
                self.not_found(head)
                return
            if (request.scheme or request.netloc or not path.startswith('/') or
                    '//' in path or '\x00' in path or '\\' in path or forbidden_path(path) or
                    any(p in {'.', '..'} or p.startswith('.') for p in path.strip('/').split('/'))):
                self.not_found(head)
                return
            if path in project.redirects:
                target, status = project.redirects[path]
                target += '?' + request.query if request.query else ''
                self.send_body(status, b'', head=head, headers={'Location': target})
                return
            file = output_path(path) if path in project.routes else assets.get(path)
            if file is None:
                self.not_found(head)
            else:
                self.send_body(200, file.read_bytes(), content_type(file), head=head)

    return Handler


class Client:
    def __init__(self, base):
        self.base, self.requests = base, 0
        # Bypass environment proxies: every request stays on our ephemeral loopback.
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def get(self, path, agent='LitbuyBestAcceptance/1.0', method='GET'):
        require(path.startswith('/') and not path.startswith('//'), f'Unsafe probe path {path!r}')
        request = Request(self.base + path, method=method, headers={
            'User-Agent': agent, 'Accept': '*/*', 'Accept-Encoding': 'identity',
        })
        try:
            response = self.opener.open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            body, headers, status = response.read(), response.headers, response.status
        self.requests += 1
        require(not body if method == 'HEAD' else headers.get('Content-Length') == str(len(body)), f'{path}: incorrect HTTP body/length')
        return status, headers, body


def assert_mime(headers, mime, label):
    require(headers.get_content_type() == mime, f'{label}: got MIME {headers.get("Content-Type")!r}, expected {mime}')
    require(headers.get('X-Content-Type-Options') == 'nosniff', f'{label}: missing nosniff')


def assert_head(client, path, status, length, mime):
    actual, headers, body = client.get(path, method='HEAD')
    require(actual == status and not body and headers.get('Content-Length') == str(length), f'{path}: incorrect HEAD status/body/length')
    assert_mime(headers, mime, path + ' HEAD')
    return headers


def verify_routes(client, project):
    agents = (
        'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
        'Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)',
        'facebookexternalhit/1.1', 'Twitterbot/1.0',
        'LitbuyBestAcceptance-NoJavaScript/1.0',
    )
    for route in sorted(ROUTES):
        expected = output_path(route).read_bytes()
        status, headers, body = client.get(route)
        require(status == 200 and body == expected, f'{route}: wrong canonical raw HTML')
        assert_mime(headers, 'text/html', route)
        doc = Document(body.decode('utf-8'), 'HTTP ' + route)
        require(doc.one('link', rel='canonical').attrs.get('href') == DOMAIN + route, f'{route}: raw HTTP canonical differs')
        assert_head(client, route, 200, len(expected), 'text/html')
        for agent in agents:
            status, headers, body = client.get(route, agent)
            require(status == 200 and body == expected, f'{route}: bot/social/no-JS received different SSR: {agent}')
            assert_mime(headers, 'text/html', route + ' bot/no-JS')
        status, headers, body = client.get(route + '?ordinary=keep%20this&x=1&x=2')
        require(status == 200 and body == expected, f'{route}: ordinary query changed route or SSR')


def verify_redirects(client, project):
    for alias, (canonical, code) in sorted(project.redirects.items()):
        for suffix in ('', '?ordinary=keep%2Bthis&q=bag%20shape&x=1&x=2'):
            probe, target = alias + suffix, canonical + suffix
            status, headers, body = client.get(probe)
            require(status == code and headers.get('Location') == target and not body, f'{probe}: alias/query contract differs')
            head = assert_head(client, probe, code, 0, 'text/html')
            require(head.get('Location') == target, f'{probe}: HEAD loses target/query')
            status, headers, body = client.get(target)
            require(status == 200 and not headers.get('Location') and body == output_path(canonical).read_bytes(), f'{probe}: redirect does not terminate in its exact canonical document')


def verify_assets(client, project, resources):
    suffixes = set()
    for resource in sorted(resources):
        path = local_file(resource)
        expected = path.read_bytes()
        status, headers, body = client.get(resource)
        require(status == 200 and body == expected and (body or resource == '/vp-icons.css'), f'{resource}: wrong/empty HTTP bytes')
        mime = content_type(path).split(';', 1)[0]
        assert_mime(headers, mime, resource)
        assert_head(client, resource, 200, len(expected), mime)
        suffixes.add(path.suffix.lower())
        if resource == '/manus-routes.json':
            require(json.loads(body) == project.manifest, 'HTTP manifest differs from source')
        elif resource == '/sitemap.xml':
            urls = [n.text for n in ET.fromstring(body).iter() if n.tag.rsplit('}', 1)[-1] == 'loc']
            require(len(urls) == len(set(urls)) == len(ROUTES) and set(urls) == {DOMAIN + r for r in ROUTES}, 'HTTP sitemap route set differs')
        elif resource == '/robots.txt':
            require(re.findall(r'^Sitemap:\s*(\S+)\s*$', body.decode(), re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'HTTP robots sitemap differs')
    require({'.woff2', '.png', '.webp', '.json', '.xml', '.txt'} <= suffixes, 'HTTP probes lack required asset MIME families')
    sample = '/images/choosing-everyday.webp'
    status, headers, body = client.get(sample + '?ordinary=1')
    require(status == 200 and body == local_file(sample).read_bytes(), 'Image query changed bytes/status')
    assert_mime(headers, 'image/webp', sample + ' query')


def verify_missing(client):
    paths = {
        '/does-not-exist', '/does-not-exist/', '/does-not-exist.html',
        '/guides/does-not-exist', '/guides/does-not-exist.html',
        '/guides/carry-shape/missing', '/guides/', '/404', '/404.html', '/404/',
        '/assets/missing.js', '/images/missing.webp', '/fonts/missing.woff2',
        '/manus-routes.json/', '/images/litbuy-best-mark.png/',
        '/scripts/check_site.py', '/scripts/check_http.py', '/.vitepress/config.mjs',
        '/node_modules/vitepress/package.json', '/.git/config', '/_redirects', '/_headers',
        '/%2e%2e/plan.md', '/images/%2e%2e/plan.md', '/images%5c..%5cplan.md',
        '/about//', '/about/index.html', '/images/', '/assets/',
        '/missing?ordinary=keep%20this', '/index.htm',
    }
    paths.update('/' + stem + suffix for stem in INTERNAL_DOCS for suffix in ('', '/', '.html', '.md'))
    expected = (DIST / '404.html').read_bytes()
    check_404_document(Document(expected.decode('utf-8'), 'HTTP 404 fallback'))
    for path in sorted(paths):
        status, headers, body = client.get(path)
        require(status == 404 and not headers.get('Location') and body == expected and body != output_path('/').read_bytes(), f'{path}: must be true404, never homepage/SPA200/redirect')
        assert_mime(headers, 'text/html', path)
        require('noindex' in (headers.get('X-Robots-Tag') or '').lower(), f'{path}: missing response noindex')
        head = assert_head(client, path, 404, len(expected), 'text/html')
        require('noindex' in (head.get('X-Robots-Tag') or '').lower(), f'{path}: HEAD loses noindex')
    for agent in ('Googlebot/2.1', 'LitbuyBestAcceptance-NoJavaScript/1.0'):
        status, headers, body = client.get('/guides/no-script-missing', agent)
        require(status == 404 and body == expected, 'Missing-page bots/no-JS need the same true404')
    return len(paths)


def main():
    project = Project()
    _, resources, _ = validate_project(project)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(project, resources))
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05},
                    name='finite-litbuy-best-http-check', daemon=True)
    started = False
    try:
        thread.start()
        started = True
        host, port = server.server_address[:2]
        client = Client(f'http://{host}:{port}')
        verify_routes(client, project)
        verify_redirects(client, project)
        verify_assets(client, project, resources)
        missing = verify_missing(client)
    finally:
        if started:
            server.shutdown()
        server.server_close()
        if started:
            thread.join(timeout=5)
            require(not thread.is_alive(), 'Finite HTTP checker failed to stop')
    print(f'PASS: {len(ROUTES)} raw-HTML routes/HEAD and identical Googlebot/Bing/Facebook/Twitter/no-JS SSR; {len(project.redirects)} query-preserving declared aliases.')
    print(f'PASS: {len(resources)} exact-byte/MIME assets including fonts/PNG/WebP/manifest/robots/XML; {missing} missing/internal true404 probes, HEAD/noindex/no-JS fallback.')
    print(f'Completed {client.requests} bounded loopback requests; temporary server closed.')
    print('Scope: declared LOCAL static-serving contract only, NOT published routing, headers, caching or deployment verification.')


if __name__ == '__main__':
    try:
        main()
    except ERRORS as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
