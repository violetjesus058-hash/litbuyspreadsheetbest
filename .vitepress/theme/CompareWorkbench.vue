<script>
// An app-scoped anchor registry keeps default instances unique, including SSR.
// Internal control IDs always come from Vue useId(), never shared counters.
const anchorsByApp = new WeakMap();
</script>

<script setup>
import { computed, getCurrentInstance, nextTick, onUnmounted, ref, useId } from 'vue';
import CatalogLink from './CatalogLink.vue';
import { comparisonCases } from './comparison-data.js';
import { getComparison, normalizeComparison } from './logic.mjs';

const props = defineProps({
  id: { type: String, default: 'compare' },
  initialUseCase: { default: undefined },
  initialPriority: { default: undefined },
  initialConstraints: { default: undefined },
});
const uid = `comparison-${useId()}`;
const app = getCurrentInstance().appContext;
if (!anchorsByApp.has(app)) anchorsByApp.set(app, new Set());
const anchors = anchorsByApp.get(app);
const requestedAnchor = props.id?.trim() || 'compare';
const anchor = anchors.has(requestedAnchor) ? `${requestedAnchor}-${uid}` : requestedAnchor;
anchors.add(anchor);
onUnmounted(() => anchors.delete(anchor));
const state = ref(normalizeComparison({
  useCase: props.initialUseCase,
  priority: props.initialPriority,
  constraints: props.initialConstraints,
}));
const result = computed(() => getComparison(state.value));
const resultStatus = ref(null);
function chooseCase(useCase) {
  if (useCase !== state.value.useCase) state.value = normalizeComparison({ useCase });
}
function choosePriority(priority) {
  state.value = normalizeComparison({ ...state.value, priority });
}
function setConstraint(id, checked) {
  const constraints = checked
    ? [...state.value.constraints, id]
    : state.value.constraints.filter((item) => item !== id);
  state.value = normalizeComparison({ ...state.value, constraints });
}
async function clearLimits() {
  state.value = { ...state.value, constraints: [] };
  await nextTick();
  resultStatus.value?.focus();
}
function reset() {
  state.value = normalizeComparison();
}
</script>

<template>
  <section :id="anchor" class="compare-workbench" :aria-labelledby="`${uid}-title`">
    <header class="comparison-heading">
      <div>
        <p class="comparison-eyebrow">A starting point, not a universal winner</p>
        <h2 :id="`${uid}-title`">Better for what?</h2>
      </div>
      <p class="comparison-intro">Pick a routine, name your priority, then set your limits. Compare generic shapes before checking any actual listing.</p>
    </header>

    <div class="comparison-controls">
      <fieldset class="comparison-use-cases">
        <legend>Your use case</legend>
        <div class="comparison-case-buttons">
          <button v-for="useCase in comparisonCases" :key="useCase.id" type="button" :data-case="useCase.id" :aria-pressed="state.useCase === useCase.id" :aria-controls="`${uid}-results`" @click="chooseCase(useCase.id)">{{ useCase.label }}</button>
        </div>
      </fieldset>
      <div class="comparison-case-context">
        <p class="comparison-case-question">{{ result.useCase.question }}</p>
        <p>{{ result.useCase.description }}</p>
      </div>
      <div class="comparison-settings">
        <fieldset class="comparison-priorities">
          <legend>What comes first? <span>Choose one</span></legend>
          <div class="comparison-priority-buttons">
            <button v-for="priority in result.useCase.priorities" :key="priority.id" type="button" :data-priority="priority.id" :aria-pressed="state.priority === priority.id" :aria-controls="`${uid}-results`" @click="choosePriority(priority.id)">{{ priority.label }}</button>
          </div>
          <p class="comparison-control-note">Changing the use case starts a fresh set of choices.</p>
        </fieldset>
        <fieldset class="comparison-limits">
          <legend>Any hard limits? <span>Optional</span></legend>
          <div v-for="constraint in result.useCase.constraints" :key="constraint.id" class="comparison-limit">
            <label :for="`${uid}-${constraint.id}`">
              <input :id="`${uid}-${constraint.id}`" type="checkbox" :data-constraint="constraint.id" :checked="state.constraints.includes(constraint.id)" :aria-describedby="`${uid}-${constraint.id}-note`" :aria-controls="`${uid}-results`" @change="setConstraint(constraint.id, $event.target.checked)" />
              <span>{{ constraint.label }}</span>
              <span class="comparison-evidence-tag">{{ constraint.kind === 'evidence' ? 'Evidence needed' : 'Shape filter' }}</span>
            </label>
            <p :id="`${uid}-${constraint.id}-note`">{{ constraint.note }}</p>
          </div>
        </fieldset>
      </div>
      <div class="comparison-controls-footer">
        <p>Local choices only. No lookup, upload or saved preferences.</p>
        <button type="button" class="comparison-reset" data-action="reset" @click="reset">Reset choices</button>
      </div>
    </div>

    <div :id="`${uid}-results`" class="comparison-results" :aria-labelledby="`${uid}-result-title`">
      <div class="comparison-result-heading">
        <h3 :id="`${uid}-result-title`">{{ result.useCase.label }}: your directions</h3>
        <p class="comparison-template-label">Editorial templates · not tested SKUs</p>
      </div>
      <p ref="resultStatus" class="comparison-result-status" role="status" aria-live="polite" aria-atomic="true" tabindex="-1">{{ result.statusText }}</p>
      <div class="comparison-rule">
        <span class="comparison-rule-label">Why this starting direction?</span>
        <p>{{ result.priority.rule }}</p>
        <p v-if="result.recommendedId && result.recommendedId !== result.priority.order[0]" class="comparison-fallback">Your limit excludes the initial direction. The first remaining direction in this stated editor rule becomes the starting point, not a universal winner.</p>
      </div>
      <div v-if="!result.eligibleCount" class="comparison-no-match">
        <h4>No match is more honest than a guess.</h4>
        <p>These templates contain no verified live-listing evidence. Unknown does not mean a product fails the requirement; it means we cannot confirm that it meets it. All excluded directions and their reasons remain below.</p>
        <button type="button" data-action="clear-limits" @click="clearLimits">Clear limits &amp; compare shapes</button>
      </div>

      <div class="comparison-options">
        <article v-for="option in result.options" :key="option.id" class="comparison-option" :class="`is-${option.status}`" :data-option="option.id" :data-status="option.status" :aria-labelledby="`${uid}-${option.id}-title`">
          <div class="comparison-option-top">
            <p class="comparison-option-status">{{ option.statusLabel }}</p>
            <h4 :id="`${uid}-${option.id}-title`">{{ option.title }}</h4>
            <p class="comparison-form">{{ option.form }}</p>
            <p class="comparison-option-description">{{ option.description }}</p>
          </div>
          <dl class="comparison-details">
            <div>
              <dt>Why consider it</dt>
              <dd>{{ option.reason }}</dd>
            </div>
            <div v-if="option.exclusionReasons.length" class="comparison-excluded-reasons">
              <dt>Why excluded here</dt>
              <dd v-for="reason in option.exclusionReasons" :key="reason.id">{{ reason.reason }}</dd>
            </div>
            <div>
              <dt>Check the actual listing</dt>
              <dd>{{ option.check }}</dd>
            </div>
            <div>
              <dt>When not to choose it</dt>
              <dd>{{ option.avoid }}</dd>
            </div>
          </dl>
          <div class="comparison-option-link">
            <CatalogLink campaign="compare" :category="option.category" class="comparison-browse" :aria-describedby="`${uid}-link-note`">Browse {{ option.categoryLabel }} ↗</CatalogLink>
          </div>
        </article>
      </div>
      <p :id="`${uid}-link-note`" class="comparison-listing-note">Browse links open category listings in a new tab, not these templates or a verified match. Confirm dimensions, materials, fit and any performance claim on the current listing before deciding.</p>
    </div>
  </section>
</template>

<style scoped>
.compare-workbench {
  --comparison-ink: var(--ink, #232328);
  --comparison-muted: var(--muted, #6f6d75);
  --comparison-line: var(--line, #dedce4);
  --comparison-paper: var(--paper, #f8f7f3);
  --comparison-purple: var(--purple, #b4a1f5);
  --comparison-purple-soft: var(--purple-soft, #efebfc);
  color: var(--comparison-ink);
  scroll-margin-top: 6rem;
  min-width: 0;
  padding-block: clamp(2.5rem, 6vw, 5.5rem);
}
.compare-workbench *, .compare-workbench *::before, .compare-workbench *::after { box-sizing: border-box; }
.compare-workbench p, .compare-workbench h2, .compare-workbench h3, .compare-workbench h4 { margin: 0; }
.comparison-heading { display: grid; grid-template-columns: 1.15fr 1fr; gap: 2rem; align-items: end; margin-bottom: 2rem; }
.comparison-eyebrow { font-size: .77rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-bottom: .75rem !important; }
.compare-workbench h2 { font-family: var(--font-heading, sans-serif); font-size: clamp(2.1rem, 4.5vw, 3.8rem); line-height: 1.04; letter-spacing: -.045em; font-weight: 600; }
.comparison-intro { max-width: 32rem; font-size: 1.05rem; line-height: 1.6; color: var(--comparison-muted); }
.comparison-controls { border: 1px solid var(--comparison-line); background: white; border-radius: 1rem; padding: clamp(1.15rem, 3vw, 2rem); }
.compare-workbench fieldset { border: 0; min-width: 0; padding: 0; margin: 0; }
.compare-workbench legend { padding: 0; margin-bottom: .8rem; font-size: .86rem; font-weight: 700; }
.compare-workbench legend span { font-size: .77rem; font-weight: 400; color: var(--comparison-muted); margin-left: .5rem; }
.compare-workbench button { min-height: 44px; max-width: 100%; border: 1px solid var(--comparison-line); border-radius: .4rem; padding: .7rem 1rem; background: white; color: var(--comparison-ink); font: inherit; font-size: .9rem; line-height: 1.35; text-align: left; cursor: pointer; transition: background-color .16s, border-color .16s; }
.compare-workbench button:hover { border-color: var(--comparison-ink); }
.compare-workbench button:focus-visible, .compare-workbench input:focus-visible, .compare-workbench :deep(a:focus-visible) { outline: 3px solid var(--comparison-ink); outline-offset: 4px; }
.comparison-case-buttons { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .65rem; }
.comparison-case-buttons button { font-family: var(--font-heading, sans-serif); font-size: 1.05rem; padding: 1rem 1.1rem; }
.comparison-case-buttons button[aria-pressed="true"] { background: var(--comparison-ink); border-color: var(--comparison-ink); color: white; }
.comparison-case-context { padding-block: 1.6rem; border-bottom: 1px solid var(--comparison-line); }
.comparison-case-context > p:last-child { color: var(--comparison-muted); font-size: .93rem; line-height: 1.6; margin-top: .35rem; max-width: 53rem; }
.comparison-case-question { font-weight: 600; font-size: 1.1rem; }
.comparison-settings { display: grid; grid-template-columns: 1fr 1fr; gap: 2.25rem; padding-top: 1.5rem; }
.comparison-priority-buttons { display: flex; flex-wrap: wrap; gap: .5rem; }
.comparison-priority-buttons button[aria-pressed="true"] { background: var(--comparison-purple-soft); border-color: var(--comparison-ink); box-shadow: inset 0 -3px 0 var(--comparison-purple); }
.comparison-control-note { font-size: .78rem; color: var(--comparison-muted); line-height: 1.55; margin-top: .85rem !important; }
.comparison-limit + .comparison-limit { margin-top: .85rem; }
.comparison-limit label { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; min-height: 44px; cursor: pointer; font-size: .9rem; font-weight: 600; }
.comparison-limit input { width: 1.1rem; height: 1.1rem; flex-shrink: 0; margin: 0 .2rem 0 0; accent-color: var(--comparison-ink); cursor: pointer; }
.comparison-evidence-tag { font-size: .65rem; font-weight: 600; border-radius: .2rem; padding: .2rem .35rem; background: var(--comparison-purple-soft); }
.comparison-limit > p { margin-left: 1.8rem; font-size: .78rem; color: var(--comparison-muted); line-height: 1.55; }
.comparison-controls-footer { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .5rem 1rem; border-top: 1px solid var(--comparison-line); margin-top: 1.5rem; padding-top: 1rem; }
.comparison-controls-footer p { color: var(--comparison-muted); font-size: .77rem; line-height: 1.5; }
.comparison-controls-footer .comparison-reset { font-size: .8rem; background: transparent; text-decoration: underline; text-underline-offset: .2em; border-color: transparent; padding-inline: .25rem; }
.comparison-results { margin-top: 2.2rem; }
.comparison-result-heading { display: flex; align-items: baseline; justify-content: space-between; flex-wrap: wrap; gap: .55rem 1rem; }
.compare-workbench h3 { font-family: var(--font-heading, sans-serif); font-size: 1.3rem; font-weight: 600; letter-spacing: -.025em; }
.comparison-template-label { color: var(--comparison-muted); font-size: .75rem; }
.comparison-result-status { margin-block: .75rem 1rem !important; line-height: 1.6; font-size: .9rem; }
.comparison-rule { background: var(--comparison-purple-soft); border-left: 3px solid var(--comparison-purple); padding: 1rem 1.2rem; line-height: 1.6; font-size: .88rem; margin-bottom: 1.3rem; }
.comparison-rule-label { display: block; font-size: .75rem; font-weight: 700; margin-bottom: .3rem; }
.comparison-fallback { margin-top: .5rem !important; }
.comparison-no-match { border: 1px solid var(--comparison-ink); padding: 1.3rem; border-radius: .5rem; margin-bottom: 1.3rem; }
.comparison-no-match h4 { font-family: var(--font-heading, sans-serif); font-size: 1.15rem; }
.comparison-no-match p { font-size: .9rem; line-height: 1.6; margin-block: .6rem 1rem; max-width: 55rem; }
.comparison-no-match button { background: var(--comparison-ink); color: white; border-color: var(--comparison-ink); }
.comparison-options { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; align-items: stretch; }
.comparison-option { min-width: 0; display: flex; flex-direction: column; background: white; border: 1px solid var(--comparison-line); border-radius: .7rem; overflow-wrap: anywhere; }
.comparison-option.is-starting { border-color: var(--comparison-ink); box-shadow: inset 0 4px 0 var(--comparison-purple); }
.comparison-option.is-excluded { background: var(--comparison-paper); border-style: dashed; }
.comparison-option-top { padding: 1.4rem 1.3rem 1.1rem; }
.comparison-option-status { display: inline-block; color: var(--comparison-ink); font-size: .68rem; font-weight: 700; background: var(--comparison-paper); border-radius: .2rem; padding: .3rem .45rem; margin-bottom: 1rem !important; }
.is-starting .comparison-option-status { background: var(--comparison-purple-soft); }
.is-excluded .comparison-option-status { background: var(--comparison-line); }
.compare-workbench .comparison-option h4 { font-family: var(--font-heading, sans-serif); font-size: clamp(1.18rem, 1.65vw, 1.5rem); font-weight: 600; letter-spacing: -.035em; line-height: 1.25; }
.comparison-form { font-size: .72rem; color: var(--comparison-muted); margin-top: .45rem !important; }
.comparison-option-description { font-size: .9rem; line-height: 1.65; margin-top: .95rem !important; }
.comparison-details { margin: 0; padding: 0 1.3rem; }
.comparison-details > div { padding-block: .95rem; border-top: 1px solid var(--comparison-line); }
.comparison-details dt { font-size: .74rem; font-weight: 700; line-height: 1.45; margin-bottom: .35rem; }
.comparison-details dd { margin: 0; font-size: .85rem; line-height: 1.65; color: var(--comparison-muted); }
.comparison-details dd + dd { margin-top: .6rem; }
.comparison-details .comparison-excluded-reasons dd { color: var(--comparison-ink); }
.comparison-option-link { margin-top: auto; padding: 1rem 1.3rem 1.3rem; }
.comparison-browse { display: inline-flex; align-items: center; min-height: 44px; max-width: 100%; color: var(--comparison-ink); font-size: .87rem; font-weight: 700; text-decoration: underline; text-underline-offset: .3em; }
.comparison-browse:hover { text-decoration-thickness: 2px; }
.comparison-listing-note { max-width: 59rem; font-size: .78rem; line-height: 1.65; color: var(--comparison-muted); margin-top: 1.1rem !important; }
@media (max-width: 850px) {
  .comparison-heading { grid-template-columns: 1fr; gap: 1rem; }
  .comparison-settings { gap: 1.5rem; }
  .comparison-options { grid-template-columns: 1fr; }
  .comparison-option-top { padding-bottom: 1rem; }
  .compare-workbench .comparison-option h4 { font-size: 1.5rem; }
  .comparison-details { display: grid; grid-template-columns: 1fr 1fr; gap: 0 1.2rem; }
}
@media (max-width: 600px) {
  .comparison-case-buttons, .comparison-settings, .comparison-details { grid-template-columns: 1fr; }
  .comparison-case-buttons button { padding-block: .85rem; }
  .comparison-priority-buttons { flex-direction: column; }
  .comparison-priority-buttons button { width: 100%; }
  .comparison-evidence-tag { max-width: 100%; }
  .comparison-limit label { column-gap: .35rem; }
  .comparison-intro { font-size: .97rem; }
  .comparison-controls-footer { align-items: flex-start; }
}
@media (prefers-reduced-motion: reduce) { .compare-workbench button { transition: none; } }
</style>
