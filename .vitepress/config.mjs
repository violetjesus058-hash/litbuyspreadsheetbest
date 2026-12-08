import { defineConfig } from "vitepress";
import { domain, siteName, description, faq } from "./theme/site-data.js";
const routePath = (relative) =>
  relative === "index.md"
    ? "/"
    : "/" + relative.replace(/(?:\/index)?\.md$/, "").replace(/\/$/, "");
export default defineConfig({
  title: "Litbuy Spreadsheet Best 2027 — Sneakers, Hoodies & Bags",
  titleTemplate: false,
  description,
  lang: "en",
  cleanUrls: true,
  appearance: false,
  lastUpdated: false,
  srcExclude: [
    "README.md",
    "plan.md",
    "TODO.md",
    "research-notes.md",
    "ASSET-SOURCES.md",
    "scripts/**",
    "public/fonts/**",
  ],
  head: [
    ["link", { rel: "icon", type: "image/png", href: "/favicon.png" }],
    ["link", { rel: "apple-touch-icon", href: "/images/litbuy-best-mark.png" }],
    [
      "link",
      {
        rel: "preload",
        as: "font",
        type: "font/woff2",
        href: "/fonts/space-grotesk-bold.woff2",
        crossorigin: "",
      },
    ],
    ["meta", { name: "theme-color", content: "#b4a1f5" }],
    [
      "meta",
      {
        name: "keywords",
        content:
          "Litbuy Spreadsheet Best, Litbuy spreadsheet 2027, Litbuy sneakers, Litbuy hoodies, Litbuy bags, Litbuy jackets",
      },
    ],
    ["meta", { property: "og:site_name", content: siteName }],
    ["meta", { property: "og:locale", content: "en_US" }],
    [
      "meta",
      {
        property: "og:image",
        content: domain + "/images/litbuy-best-mark.png",
      },
    ],
    [
      "meta",
      {
        property: "og:image:alt",
        content: "Litbuy Spreadsheet Best independent comparison mark",
      },
    ],
    ["meta", { name: "twitter:card", content: "summary" }],
    [
      "meta",
      {
        name: "twitter:image",
        content: domain + "/images/litbuy-best-mark.png",
      },
    ],
  ],
  transformHead({ pageData, title, description: fallback }) {
    if (pageData.isNotFound || pageData.relativePath === "404.md")
      return [["meta", { name: "robots", content: "noindex, follow" }]];
    const path = routePath(pageData.relativePath),
      url = domain + path;
    const desc = pageData.frontmatter.description || fallback || description;
    const head = [
      ["link", { rel: "canonical", href: url }],
      [
        "meta",
        { property: "og:type", content: path === "/" ? "website" : "article" },
      ],
      ["meta", { property: "og:title", content: title }],
      ["meta", { property: "og:description", content: desc }],
      ["meta", { property: "og:url", content: url }],
      ["meta", { name: "twitter:title", content: title }],
      ["meta", { name: "twitter:description", content: desc }],
    ];
    if (path === "/") {
      head.push([
        "meta",
        {
          name: "google-site-verification",
          content: "7imFO-on8eCrUG9YMhcn65hofmyBzAoHaMfzRjOXJRM",
        },
      ]);
    }
    const schema =
      path === "/"
        ? {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            mainEntity: faq.map(({ question, answer }) => ({
              "@type": "Question",
              name: question,
              acceptedAnswer: { "@type": "Answer", text: answer },
            })),
          }
        : {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            itemListElement: [
              {
                "@type": "ListItem",
                position: 1,
                name: siteName,
                item: domain + "/",
              },
              {
                "@type": "ListItem",
                position: 2,
                name: pageData.title,
                item: url,
              },
            ],
          };
    head.push([
      "script",
      { type: "application/ld+json" },
      JSON.stringify(schema).replace(/</g, "\\u003c"),
    ]);
    return head;
  },
  transformHtml(html, id) {
    if (!id.endsWith("404.html")) return html;
    return html.replace(
      "</body>",
      '<noscript><main><h1>Page not found</h1><p>This address has no Litbuy comparison or guide. Return home to compare everyday product directions.</p><a href="/">Back to Litbuy Spreadsheet Best</a></main></noscript></body>',
    );
  },
  sitemap: { hostname: domain },
  markdown: { externalLinks: { target: "_blank", rel: "noopener noreferrer" } },
  vite: {
    server: {
      host: "0.0.0.0",
      port: 3000,
      strictPort: true,
      allowedHosts: true,
    },
  },
});
