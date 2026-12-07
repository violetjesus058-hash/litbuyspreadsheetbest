<script setup>
import { computed } from "vue";
import { useData } from "vitepress";
import HomePage from "./HomePage.vue";
import SiteFooter from "./SiteFooter.vue";
import CatalogLink from "./CatalogLink.vue";
const { page, frontmatter } = useData();
const isHome = computed(() => page.value.relativePath === "index.md");
</script>
<template>
  <a href="#main-content" class="skip-link">Skip to content</a>
  <div class="announcement">
    <div class="wide">
      <span>Independent choices. No universal winners.</span
      ><a href="/our-method"
        >How we compare <span aria-hidden="true">↗</span></a
      >
    </div>
  </div>
  <header class="site-header wide">
    <a class="site-brand" href="/" aria-label="Litbuy Spreadsheet Best home">
      <img
        src="/images/litbuy-best-mark.svg"
        width="38"
        height="38"
        alt="Litbuy Spreadsheet Best independent comparison mark"
      />
      <span
        >Litbuy<span class="brand-detail"
          >Spreadsheet Best<span class="brand-dot">.</span></span
        ></span
      >
    </a>
    <nav class="main-nav" aria-label="Main navigation">
      <a href="/#compare">Compare options</a
      ><a href="/#reading">Reading guides</a
      ><a href="/our-method">Our method</a>
    </nav>
    <CatalogLink campaign="nav" class="button button-dark nav-catalog"
      >Browse Litbuy <span aria-hidden="true">↗</span></CatalogLink
    >
  </header>
  <HomePage v-if="isHome" />
  <main
    v-else-if="!page.isNotFound"
    id="main-content"
    class="article-shell wide"
  >
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <a href="/">Home</a><span aria-hidden="true">/</span
      ><span>{{ page.title }}</span>
    </nav>
    <header class="article-heading">
      <p class="eyebrow">{{ frontmatter.topic || "THE INDEPENDENT GUIDE" }}</p>
      <h1>{{ page.title }}</h1>
      <p class="article-deck">{{ frontmatter.description }}</p>
      <p v-if="frontmatter.readTime" class="article-meta">
        {{ frontmatter.readTime }} · Editorial guidance, not a tested-product
        ranking
      </p>
    </header>
    <div class="article-grid">
      <article class="article-body"><Content /></article>
      <aside class="article-aside" aria-label="A useful next step">
        <span class="aside-marker" aria-hidden="true">↗</span>
        <p class="eyebrow">MAKE IT YOURS</p>
        <h2>Bring your own priorities.</h2>
        <p>
          The comparison is a place to start. The current listing is where the
          details need to stand up.
        </p>
        <a class="button button-outline" href="/#compare"
          >Try the comparison →</a
        ><CatalogLink campaign="guide" class="text-link"
          >Browse the Litbuy catalog ↗</CatalogLink
        ><a class="muted-link" href="/our-method">Read our comparison method</a>
      </aside>
    </div>
    <div class="article-end">
      <a href="/#reading">← All reading guides</a
      ><span>Choose with context, not a score.</span>
    </div>
  </main>
  <main v-else id="main-content" class="not-found wide">
    <p class="eyebrow">404 / NO MATCH FOR THIS ADDRESS</p>
    <h1>This page is not an option.</h1>
    <p>
      The address may have changed, or the page does not exist. Start again with
      the comparison or the reading guides.
    </p>
    <a href="/" class="button button-dark">Back to the guide →</a>
  </main>
  <SiteFooter />
</template>
