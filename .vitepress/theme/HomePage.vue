<script setup>
import CompareWorkbench from "./CompareWorkbench.vue";
import CatalogLink from "./CatalogLink.vue";
import { faq, guides } from "./site-data.js";
import { categories, discord } from "./catalog-data.js";
</script>
<template>
  <main id="main-content">
    <section class="hero wide" aria-labelledby="home-title">
      <div class="hero-copy">
        <p class="eyebrow">
          <span class="tiny-square" aria-hidden="true"></span> THE EVERYDAY
          DECISION EDIT / 2027
        </p>
        <h1 id="home-title">
          Litbuy <span class="hero-title-subject">Spreadsheet <em>Best</em></span>
        </h1>
        <p class="hero-deck">
          Sneakers, hoodies &amp; bags.<br />Find the right fit for your everyday.
        </p>
        <p class="hero-explanation">
          Explore Litbuy spreadsheet finds for sneakers, hoodies, jackets and
          bags. Compare everyday options by your priorities, see the trade-offs,
          then browse the category that fits your needs.
        </p>
        <div class="hero-actions">
          <a class="button button-dark" href="#compare"
            >Find my starting point <span aria-hidden="true">↘</span></a
          ><CatalogLink campaign="hero" class="text-link"
            >Browse all finds ↗</CatalogLink
          >
        </div>
        <p class="small-note">
          Independent guide · No scores · No sales pitch disguised as testing
        </p>
      </div>
      <figure class="hero-visual">
        <img
          src="/images/choosing-everyday.webp"
          width="1200"
          height="900"
          alt="Original concept illustration of an unbranded crossbody bag, everyday sneaker and overshirt on lilac display platforms"
          fetchpriority="high"
        />
        <div class="image-ticket">
          <span class="ticket-dot" aria-hidden="true"></span> YOUR DAY. YOUR
          CRITERIA.
        </div>
        <figcaption>
          Concept illustration. Not actual catalog items or order QC.
        </figcaption>
      </figure>
    </section>
    <div class="principles-strip wide">
      <p><span aria-hidden="true">01</span> Start with the use.</p>
      <p><span aria-hidden="true">02</span> Name the compromise.</p>
      <p><span aria-hidden="true">03</span> Check the real listing.</p>
    </div>
    <div class="workbench-wrap wide"><CompareWorkbench /></div>
    <section class="method-note wide" aria-labelledby="method-heading">
      <p class="eyebrow">A BETTER QUESTION</p>
      <div>
        <h2 id="method-heading">“Best for what?”<br />changes the answer.</h2>
        <p>
          A product can suit your style and still be wrong for your routine. Our
          comparison uses clearly defined shapes and preferences, not a claim
          that we tested every item. Unknown details stay unknown.
        </p>
        <a class="text-link" href="/our-method"
          >See what the comparison can — and cannot — tell you ↗</a
        >
      </div>
    </section>
    <section class="category-section wide" aria-labelledby="category-heading">
      <div class="section-head">
        <div>
          <p class="eyebrow">KNOW WHAT YOU NEED?</p>
          <h2 id="category-heading">Take the direct route.</h2>
        </div>
        <p>
          Open the category. Check the actual item.<br />All links lead to the
          external Litbuy catalog.
        </p>
      </div>
      <nav class="category-band" aria-label="Browse Litbuy product categories">
        <CatalogLink
          v-for="item in categories"
          :key="item.value"
          :category="item.value"
          campaign="category"
          >{{ item.label }} <span aria-hidden="true">↗</span></CatalogLink
        >
      </nav>
    </section>
    <section class="before-section wide" aria-labelledby="before-heading">
      <div class="section-head">
        <div>
          <p class="eyebrow">BEFORE A FIND BECOMES AN ORDER</p>
          <h2 id="before-heading">Three details worth slowing down for.</h2>
        </div>
      </div>
      <div class="before-notes">
        <article>
          <span class="note-symbol" aria-hidden="true">↔</span>
          <h3>The image is a reference.</h3>
          <p>
            Catalog pictures help you investigate. Your own order needs its own
            warehouse checks; a reference image is not a promise about the item
            you receive.
          </p>
        </article>
        <article>
          <span class="note-symbol" aria-hidden="true">+</span>
          <h3>The price is not the whole cost.</h3>
          <p>
            Item purchasing and international shipping can happen in separate
            stages. Compare the full expected cost, not just the attractive
            first number.
          </p>
        </article>
        <article>
          <span class="note-symbol" aria-hidden="true">↩</span>
          <h3>A deal-breaker is still a deal-breaker.</h3>
          <p>
            Missing dimensions, unclear return terms or an unsuitable shipping
            route are reasons to pause. An appealing photo does not fill an
            evidence gap.
          </p>
        </article>
      </div>
      <a class="text-link" href="/guides/when-to-walk-away"
        >Know when to walk away ↗</a
      >
    </section>
    <section
      id="reading"
      class="reading-section wide"
      aria-labelledby="reading-heading"
    >
      <div class="section-head">
        <div>
          <p class="eyebrow">GOOD CHOICES START WITH CONTEXT</p>
          <h2 id="reading-heading">
            A little reading.<br />A clearer decision.
          </h2>
        </div>
        <a class="text-link" href="/our-method"
          >The thinking behind this guide ↗</a
        >
      </div>
      <div class="guide-list">
        <a
          v-for="guide in guides"
          :key="guide.path"
          :href="guide.path"
          class="guide-card"
          ><div class="guide-card-top">
            <span>{{ guide.tag }}</span
            ><span>{{ guide.number }}</span>
          </div>
          <h3>{{ guide.title }}</h3>
          <p>{{ guide.description }}</p>
          <div class="guide-card-bottom">
            <span>{{ guide.time }}</span
            ><span aria-label="Read guide">Read the guide ↗</span>
          </div></a
        >
      </div>
    </section>
    <section class="faq-section wide" aria-labelledby="faq-heading">
      <div>
        <p class="eyebrow">A FEW STRAIGHT ANSWERS</p>
        <h2 id="faq-heading">Before you<br />open another tab.</h2>
        <p>
          What this guide does, what it does not do, and where your own checks
          begin.
        </p>
      </div>
      <div class="faq-list">
        <details v-for="item in faq" :key="item.question">
          <summary>
            {{ item.question }}<span aria-hidden="true">+</span>
          </summary>
          <p>{{ item.answer }}</p>
        </details>
      </div>
    </section>
    <section class="community-band wide" aria-labelledby="community-heading">
      <div>
        <p class="eyebrow">STILL WEIGHING IT UP?</p>
        <h2 id="community-heading">Talk it through.</h2>
        <p>
          Ask about finding products or discuss after-sales experiences. Keep
          personal order details private; this is community discussion, not
          official support.
        </p>
      </div>
      <a
        :href="discord"
        class="button button-dark"
        target="_blank"
        rel="noopener noreferrer"
        >Join the Discord discussion ↗</a
      >
    </section>
  </main>
</template>
