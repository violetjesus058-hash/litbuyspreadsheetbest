import { comparisonCases, defaultUseCase } from './comparison-data.js';
import { categories, brands } from './catalog-data.js';

const clean = (value) => typeof value === 'string' ? value.trim().toLowerCase() : '';
const record = (value) => value !== null && typeof value === 'object' && !Array.isArray(value) ? value : {};
const campaigns = new Set(['nav', 'hero', 'compare', 'category', 'guide', 'method', 'footer_cta', 'footer_category', 'footer_brand']);
const catalogBase = 'https://productsite-8wf.pages.dev/?view=styles&platform=litbuy';

export function buildCatalogUrl(input = {}) {
  const { category, brand, campaign } = record(input);
  const url = new URL(catalogBase);
  const categoryValue = categories.find((item) => clean(item.value) === clean(category) && clean(category));
  const brandValue = brands.find((item) => clean(item.value) === clean(brand) && clean(brand));
  if (categoryValue) url.searchParams.set('category', categoryValue.value);
  if (brandValue) url.searchParams.set('brand', brandValue.value);
  url.searchParams.set('utm_source', 'litbuy_best_match');
  url.searchParams.set('utm_medium', 'referral');
  url.searchParams.set('utm_campaign', campaigns.has(clean(campaign)) ? clean(campaign) : 'nav');
  return url.href;
}

export function normalizeUseCase(value) {
  return comparisonCases.some((item) => item.id === clean(value)) ? clean(value) : defaultUseCase;
}

export function normalizeComparison(input = {}) {
  const value = record(input);
  const useCase = normalizeUseCase(value.useCase);
  const definition = comparisonCases.find((item) => item.id === useCase);
  const priority = definition.priorities.some((item) => item.id === clean(value.priority))
    ? clean(value.priority) : definition.priorities[0].id;
  const requested = Array.isArray(value.constraints) ? new Set(value.constraints.map(clean)) : new Set();
  const constraints = definition.constraints.filter((item) => requested.has(item.id)).map((item) => item.id);
  return { useCase, priority, constraints };
}

// Stable display order; the explicit editor rule chooses a starting direction,
// then the first still-eligible fallback. No score, weight or product ranking.
export function getComparison(input = {}) {
  const state = normalizeComparison(input);
  const useCase = comparisonCases.find((item) => item.id === state.useCase);
  const priority = useCase.priorities.find((item) => item.id === state.priority);
  const limits = useCase.constraints.filter((item) => state.constraints.includes(item.id));
  const options = useCase.options.map((option) => {
    const exclusionReasons = limits
      .filter((limit) => limit.kind === 'evidence' || limit.excludes.includes(option.id))
      .map((limit) => ({ id: limit.id, unknown: limit.kind === 'evidence', reason: limit.reason }));
    return { ...option, exclusionReasons, reason: option.reasons[priority.id] };
  });
  const recommendedId = priority.order.find((id) => options.some((option) => option.id === id && option.exclusionReasons.length === 0)) ?? null;
  const eligibleCount = options.filter((option) => option.exclusionReasons.length === 0).length;
  return {
    state,
    useCase,
    priority,
    recommendedId,
    eligibleCount,
    excludedCount: options.length - eligibleCount,
    options: options.map((option) => {
      const status = option.exclusionReasons.length ? 'excluded' : option.id === recommendedId ? 'starting' : 'alternative';
      return { ...option, status, statusLabel: { starting: 'Starting direction', alternative: 'Alternative direction', excluded: 'Excluded by a limit' }[status] };
    }),
    statusText: eligibleCount === 0
      ? 'No matching templates. All 3 directions are excluded by your limits; unknown listing evidence cannot satisfy a requirement.'
      : `${eligibleCount} of 3 templates remain: 1 starting direction, ${eligibleCount - 1} ${eligibleCount - 1 === 1 ? 'alternative' : 'alternatives'}, ${options.length - eligibleCount} excluded. This is an editorial starting point, not a verified product match.`,
  };
}
