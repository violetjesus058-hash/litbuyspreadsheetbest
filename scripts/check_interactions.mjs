import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { nextTick } from 'vue';
import { find, text, mount, mountMany, renderSSR, buttons, inputs, cleanup } from './vue-test-harness.mjs';
import { comparisonCases } from '../.vitepress/theme/comparison-data.js';
import { buildCatalogUrl, getComparison, normalizeComparison, normalizeUseCase } from '../.vitepress/theme/logic.mjs';
import { categories, brands } from '../.vitepress/theme/catalog-data.js';

let groups = 0;
const views = [];
const report = (message) => console.log(`PASS ${++groups}. ${message}`);
const byClass = (root, name) => find(root, (node) => String(node.props.class || '').split(/\s+/).includes(name));
const cards = (view) => byClass(view.root, 'comparison-option');
const starting = (view) => cards(view).find((node) => node.props['data-status'] === 'starting')?.props['data-option'] ?? null;
const status = (view) => byClass(view.root, 'comparison-result-status')[0];
const button = (view, key, value) => buttons(view, (node) => node.props[key] === value)[0];
async function view(props = {}) {
  const result = await mount('CompareWorkbench', props);
  views.push(result);
  return result;
}
async function click(node) {
  assert(node, 'Missing button');
  assert.equal(node.type, 'button');
  assert.equal(node.props.type, 'button');
  await node.props.onClick();
  await nextTick();
}
async function check(view, id, checked) {
  const input = inputs(view).find((node) => node.props['data-constraint'] === id);
  assert(input, `Missing checkbox ${id}`);
  assert.equal(input.props.type, 'checkbox');
  // Dispatch the same checked boolean delivered by a native checkbox change.
  input.checked = checked;
  await input.props.onChange({ target: input });
  await nextTick();
  assert.equal(input.props.checked, checked);
}
function verifyReferences(root) {
  const nodes = find(root, (node) => node.props.id);
  const ids = nodes.map((node) => node.props.id);
  assert.equal(ids.length, new Set(ids).size, 'All same-app IDs must be unique');
  for (const node of find(root, () => true)) {
    for (const attr of ['aria-controls', 'aria-describedby', 'aria-labelledby', 'for']) {
      if (!node.props[attr]) continue;
      for (const id of node.props[attr].split(/\s+/)) assert(ids.includes(id), `${attr} references missing ${id}`);
    }
  }
}
function verifyLinks(view, useCase) {
  const links = byClass(view.root, 'comparison-browse');
  assert.equal(links.length, 3);
  for (const [index, link] of links.entries()) {
    const option = useCase.options[index];
    assert.equal(link.type, 'a', 'Must inspect the actual rendered CatalogLink anchor');
    assert.equal(link.props.target, '_blank');
    assert.deepEqual(new Set(link.props.rel.split(/\s+/)), new Set(['nofollow', 'sponsored', 'noopener', 'noreferrer']));
    assert.equal(text(link).trim(), `Browse ${option.categoryLabel} ↗`);
    const url = new URL(link.props.href);
    assert.equal(url.origin, 'https://productsite-8wf.pages.dev');
    assert.equal(url.searchParams.get('view'), 'styles');
    assert.equal(url.searchParams.get('platform'), 'litbuy');
    assert.equal(url.searchParams.get('category'), option.category);
    assert.equal(url.searchParams.get('utm_campaign'), 'compare');
    assert.equal(url.searchParams.get('utm_source'), 'litbuy_best_match');
    assert.equal(url.searchParams.get('utm_medium'), 'referral');
    assert.equal(url.searchParams.size, 6);
  }
}

try {
  const base = new URL(buildCatalogUrl());
  assert.deepEqual(Object.fromEntries(base.searchParams), { view: 'styles', platform: 'litbuy', utm_source: 'litbuy_best_match', utm_medium: 'referral', utm_campaign: 'nav' });
  for (const category of categories) assert.equal(new URL(buildCatalogUrl({ category: category.value })).searchParams.get('category'), category.value);
  for (const brand of brands) assert.equal(new URL(buildCatalogUrl({ brand: brand.value })).searchParams.get('brand'), brand.value);
  for (const campaign of ['nav', 'hero', 'compare', 'category', 'guide', 'method', 'footer_cta', 'footer_category', 'footer_brand']) assert.equal(new URL(buildCatalogUrl({ campaign })).searchParams.get('utm_campaign'), campaign);
  assert.equal(new URL(buildCatalogUrl({ category: 'hoodies,sweaters' })).searchParams.get('category'), 'hoodies,sweaters');
  for (const bad of [null, 42, [], '', { category: 'shoe&qc=available', brand: 'invented', campaign: 'untrusted' }, { category: {}, brand: [], campaign: {} }]) {
    const url = new URL(buildCatalogUrl(bad));
    assert.equal(url.searchParams.get('category'), null);
    assert.equal(url.searchParams.get('brand'), null);
    assert.equal(url.searchParams.get('utm_campaign'), 'nav');
    assert.equal(url.searchParams.get('qc'), null);
  }
  report('catalog allowlists, every campaign, combined category and hostile/invalid input preserve the original query');

  assert.equal(comparisonCases.length, 3);
  assert.deepEqual(normalizeComparison(), { useCase: 'carry', priority: 'hands-free', constraints: [] });
  assert.equal(normalizeUseCase(' LAYERS '), 'layers');
  for (const bad of [null, undefined, 42, [], {}, 'unknown']) assert.deepEqual(normalizeComparison(bad), normalizeComparison());
  assert.deepEqual(normalizeComparison({ useCase: ' SHOES ', priority: ' STEP-IN ', constraints: [' NO-LACES ', 'no-laces', 'front-opening', {}, 'unknown'] }), { useCase: 'shoes', priority: 'step-in', constraints: ['no-laces'] });
  for (const useCase of comparisonCases) {
    assert.equal(useCase.options.length, 3);
    assert.equal(useCase.priorities.length, 3);
    assert.equal(useCase.constraints.length, 2);
    const form = useCase.constraints.find((item) => item.kind === 'form');
    const evidence = useCase.constraints.find((item) => item.kind === 'evidence');
    for (const priority of useCase.priorities) {
      assert.equal(getComparison({ useCase: useCase.id, priority: priority.id }).recommendedId, priority.order[0]);
      for (const constraints of [[], [form.id], [evidence.id], [form.id, evidence.id]]) {
        const result = getComparison({ useCase: useCase.id, priority: priority.id, constraints });
        const expected = constraints.includes(evidence.id) ? [] : useCase.options.filter((item) => !constraints.includes(form.id) || !form.excludes.includes(item.id));
        assert.equal(result.eligibleCount, expected.length);
        assert.equal(result.excludedCount, 3 - expected.length);
        assert.equal(result.options.length, 3, 'Alternatives and exclusions remain inspectable');
        const expectedStarting = priority.order.find((id) => expected.some((item) => item.id === id)) ?? null;
        assert.equal(result.recommendedId, expectedStarting);
        if (constraints.includes(evidence.id)) {
          assert.equal(result.recommendedId, null);
          assert(result.options.every((item) => item.status === 'excluded' && item.exclusionReasons.some((reason) => reason.unknown && reason.reason.startsWith('Unknown:'))));
        }
      }
    }
  }
  report('all 36 priority/limit combinations use explicit editor rules; unknown evidence never qualifies');

  const initial = await view();
  assert.equal(cards(initial).length, 3);
  assert.equal(starting(initial), 'backpack');
  assert.equal(byClass(initial.root, 'compare-workbench')[0].props.id, 'compare');
  assert.equal(button(initial, 'data-case', 'carry').props['aria-pressed'], true);
  assert.equal(button(initial, 'data-priority', 'hands-free').props['aria-pressed'], true);
  assert.equal(status(initial).props.role, 'status');
  assert.equal(status(initial).props['aria-live'], 'polite');
  assert.equal(status(initial).props['aria-atomic'], 'true');
  assert(text(status(initial)).includes('3 of 3 templates remain'));
  for (const option of comparisonCases[0].options) {
    assert(text(initial.root).includes(option.description));
    assert(text(initial.root).includes(option.check));
    assert(text(initial.root).includes(option.avoid));
  }
  verifyReferences(initial.root);
  report('default component renders all three complete templates, honest status and matching labels/ARIA');

  for (const useCase of comparisonCases) {
    const active = await view();
    await click(button(active, 'data-case', useCase.id));
    assert.equal(button(active, 'data-case', useCase.id).props['aria-pressed'], true);
    verifyLinks(active, useCase);
    for (const priority of useCase.priorities) {
      await click(button(active, 'data-priority', priority.id));
      assert.equal(starting(active), priority.order[0]);
      assert.equal(buttons(active, (node) => node.props['data-priority'] && node.props['aria-pressed']).length, 1);
      assert(text(active.root).includes(priority.rule));
      assert.equal(cards(active).filter((node) => node.props['data-status'] === 'alternative').length, 2);
      assert.equal(cards(active).length, 3);
    }
  }
  report('all 9 actual priority buttons change starting directions; real CatalogLink anchors preserve exact mappings/attributes');

  for (const useCase of comparisonCases) {
    const active = await view({ initialUseCase: useCase.id });
    const form = useCase.constraints.find((item) => item.kind === 'form');
    const evidence = useCase.constraints.find((item) => item.kind === 'evidence');
    await check(active, form.id, true);
    assert.equal(cards(active).filter((node) => node.props['data-status'] === 'excluded').length, form.excludes.length);
    for (const excluded of form.excludes) {
      const card = cards(active).find((node) => node.props['data-option'] === excluded);
      assert(text(card).includes(form.reason));
    }
    assert(starting(active), 'Structural filter retains a fallback direction');
    assert(text(active.root).includes('Your limit excludes the initial direction'));
    await check(active, form.id, false);
    assert.equal(starting(active), useCase.priorities[0].order[0]);
    await check(active, evidence.id, true);
    assert.equal(starting(active), null);
    assert(text(status(active)).includes('No matching templates'));
    assert.equal(byClass(active.root, 'comparison-no-match').length, 1);
    assert.equal(cards(active).length, 3);
    assert.equal(cards(active).filter((node) => node.props['data-status'] === 'excluded').length, 3);
    for (const card of cards(active)) assert(text(card).includes(evidence.reason));
    await check(active, form.id, true);
    assert.equal(starting(active), null);
    await click(button(active, 'data-action', 'clear-limits'));
    assert.equal(byClass(active.root, 'comparison-no-match').length, 0);
    assert.equal(inputs(active).filter((node) => node.checked).length, 0);
    assert.equal(starting(active), useCase.priorities[0].order[0]);
    assert.equal(status(active).focused, true, 'Focus moves to results after no-match button disappears');
    assert.equal(button(active, 'data-case', useCase.id).props['aria-pressed'], true);
    await click(button(active, 'data-priority', useCase.priorities[2].id));
    await click(button(active, 'data-action', 'reset'));
    assert.equal(starting(active), 'backpack');
    assert.equal(button(active, 'data-case', 'carry').props['aria-pressed'], true);
    assert.equal(inputs(active).filter((node) => node.checked).length, 0);
  }
  report('native checkbox on/off, fallback, combined limits, all 3 truthful no-match states, clear/reset and focus recovery');

  for (const props of [
    { initialUseCase: null, initialPriority: {}, initialConstraints: true },
    { initialUseCase: 'bad', initialPriority: 'step-in', initialConstraints: ['no-laces'] },
    { initialUseCase: [], initialPriority: [], initialConstraints: 'no-back-carry' },
  ]) {
    const active = await view(props);
    assert.equal(starting(active), 'backpack');
    assert.equal(inputs(active).filter((node) => node.checked).length, 0);
  }
  const normalized = await view({ initialUseCase: ' SHOES ', initialPriority: ' STEP-IN ', initialConstraints: ['NO-LACES', 'no-laces', 'unknown'] });
  assert.equal(starting(normalized), 'slip-on');
  assert.equal(inputs(normalized).filter((node) => node.checked).length, 1);
  const unknown = await view({ initialUseCase: 'layers', initialPriority: 'outer-layer', initialConstraints: ['verified-weather-protection'] });
  assert.equal(starting(unknown), null);
  await click(button(unknown, 'data-case', 'carry'));
  assert.equal(starting(unknown), 'backpack');
  assert.equal(inputs(unknown).filter((node) => node.checked).length, 0);
  report('valid/invalid initial props normalize deterministically; changing use case clears stale priorities and limits');

  const pair = await mountMany('CompareWorkbench');
  views.push(pair);
  verifyReferences(pair.root);
  const roots = byClass(pair.root, 'compare-workbench');
  assert.equal(roots.length, 2);
  assert.equal(roots[0].props.id, 'compare');
  assert.notEqual(roots[1].props.id, 'compare');
  const first = { root: roots[0] };
  const second = { root: roots[1] };
  await click(button(first, 'data-case', 'shoes'));
  await check(first, 'verified-waterproofing', true);
  assert.equal(starting(first), null);
  assert.equal(starting(second), 'backpack');
  assert.equal(inputs(second).filter((node) => node.checked).length, 0);
  await click(button(second, 'data-priority', 'handheld'));
  assert.equal(starting(second), 'tote');
  assert.equal(starting(first), null);
  await click(button(first, 'data-action', 'reset'));
  assert.equal(starting(first), 'backpack');
  assert.equal(starting(second), 'tote');
  verifyReferences(pair.root);
  report('two default same-app instances have unique useId references/anchors and independent use case, priority, limits and reset');

  const html = await renderSSR('CompareWorkbench');
  assert(html.includes('id="compare"'));
  assert.equal((html.match(/class="comparison-option /g) || []).length, 3);
  for (const option of comparisonCases[0].options) assert(html.includes(option.title));
  assert(html.includes('Check the actual listing'));
  assert(html.includes('When not to choose it'));
  assert(html.includes('aria-live="polite"'));
  const noMatchHtml = await renderSSR('CompareWorkbench', { initialUseCase: 'shoes', initialConstraints: ['verified-waterproofing'] });
  assert(noMatchHtml.includes('No matching templates'));
  assert(noMatchHtml.includes('Unknown: waterproofing'));
  const source = await readFile(new URL('../.vitepress/theme/CompareWorkbench.vue', import.meta.url), 'utf8');
  assert(!/\b(?:fetch|localStorage|sessionStorage)\s*[.(]/.test(source));
  assert(source.includes('prefers-reduced-motion'));
  assert(source.includes(':focus-visible'));
  assert(source.includes('grid-template-columns: 1fr'));
  report('actual Vue SSR includes complete default/no-match content; local-state, focus/reduced-motion and mobile-stack source contracts');
  console.log(`\n${groups} focused comparison interaction groups passed (actual Vue custom renderer + SSR; no browser or pixel-layout claim).`);
} finally {
  for (const { app } of views) app.unmount();
  await cleanup();
}
