# Litbuy Spreadsheet Best

Independent English-language product-navigation and editorial site for Litbuy-related catalog discovery. Compare product-type directions by use case, priorities and deal-breakers rather than stars, invented product tests or universal rankings. This site does not sell products and is not affiliated with Litbuy.

## Local development

Use Node22 and pnpm10.15.1. Run `pnpm install --frozen-lockfile`, then `pnpm run dev --host 0.0.0.0 --port 3000`. Build with `pnpm run build`. The production static directory is `.vitepress/dist`.

`pnpm run check` validates built HTML and actual Vue comparison interactions. `pnpm run check:http` starts a finite local static-contract server for HTTP checks and closes it afterwards. These tests do not prove a production deployment or browser pixel layout.

## Static deployment

For Cloudflare Pages, use this repository as the project root, build command `pnpm install --frozen-lockfile && pnpm run build`, output `.vitepress/dist`, and Node22. The public origin is `https://litbuyspreadsheetbest.com`. Content pages use clean URLs without a trailing slash; the homepage is `/`. Keep the explicit aliases in `public/_redirects`, native `404.html` behavior and MIME-safe headers. Do not add an all-path rewrite to the homepage.

A successful source push or Actions build is not proof that Cloudflare has deployed or that Google has indexed the pages. No automatic publishing or Search Console verification is performed by this repository.

## Routes and content

Seven substantive routes: `/`, `/guides/carry-shape`, `/guides/layers-with-tradeoffs`, `/guides/when-to-walk-away`, `/our-method`, `/about` and `/privacy-policy`. VitePress produces meaningful initial HTML, route-specific metadata/canonicals, six visible/source-matched FAQ pairs, inner breadcrumbs, sitemap and robots. Internal planning, research, source provenance and scripts do not become content routes.

The homepage introduces the comparison, gives direct catalog/category access, explains three pre-order boundaries, links three original trade-off guides and offers community discussion. The shared dark directory footer includes actual category and brand navigation and exactly two short disclosures. The header uses the full repository-related site name.

## Comparison behavior

The three use cases are Everyday carry, Flexible layers and One-pair days. Each has three generic editorial templates, not verified catalog products. Priority choices change the written starting direction. Structural constraints expose exclusions; listing-evidence requirements reject unknowns instead of inventing confirmation. No-match, clear-limits and reset controls are real. The controls use unique IDs, truthful states, native inputs and a live result summary, and instances are independent.

All state remains in memory for the page visit. There is no live product lookup, account, payment, order, comment or shared voting backend. Comparison code does not upload selections or write cookies/localStorage/sessionStorage. The privacy page distinguishes this from hosting/network processing and external services.

## Outbound links and independence

Catalog links use `https://productsite-8wf.pages.dev/?view=styles&platform=litbuy`, supported category/brand filters only, `utm_source=litbuy_best_match`, `utm_medium=referral` and section-specific campaigns. Every product link opens a new tab with `rel="nofollow sponsored noopener noreferrer"`. No `qc=available`, invented price filter, coupon or signup endpoint is used.

Discord `https://discord.gg/jtc399kUQV` is for finding products and discussing after-sales, not official Litbuy support. Reference imagery is not order-specific warehouse QC. Product prices, seller terms, measurements, route restrictions and final charges must be checked at the actual current listing/service.

## Assets

One original generic hero illustration appears once; it is not real product inventory or a QC photograph. The mark is original geometric SVG with local PNG/favicon derivatives. Space Grotesk and Source Sans 3 are self-hosted with their SIL Open Font License texts. See ASSET-SOURCES.md for provenance. Native site metadata uses the mark until a separate sharing-image design is requested.
