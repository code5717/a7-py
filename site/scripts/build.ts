import { mkdir, rm, cp, writeFile } from "node:fs/promises";
import path from "node:path";
import { brandMark, icon } from "./icons";
import { renderWorkbench, renderPipelineSvg, renderArraySliceSvg, renderMemoryFlowSvg, renderStatusBreakdownSvg } from "./visuals";
import { diagramSlots } from "../content/diagrams";
import { searchEntries } from "./search";
import {
  BASE,
  ORIGIN,
  ROOT,
  GROUPS,
  readRegistry,
  exportsFor,
  escapeHtml as e,
  docHref,
  type Doc,
} from "./content";

const docs = await readRegistry();
const DIST = path.join(ROOT, "dist");
const HERO_CLI_CMD = "uv run a7 run examples/001_hello.a7";

function navigation(active: string): string {
  return GROUPS.map((group) => {
    const groupDocs = docs.filter((d) => d.group === group);
    const items: string[] = [];
    let inSublist = false;

    for (const d of groupDocs) {
      const isSub = d.slug.startsWith("language/");
      if (isSub && !inSublist) {
        items.push('<div class="nav-sublist">');
        inSublist = true;
      } else if (!isSub && inSublist) {
        items.push("</div>");
        inSublist = false;
      }
      const current = d.slug === active ? ' aria-current="page"' : "";
      const cls = isSub ? ' class="nav-sub"' : "";
      items.push(`<a href="${docHref(d.slug)}"${cls}${current}>${e(d.nav)}</a>`);
    }
    if (inSublist) items.push("</div>");

    return `<section class="nav-group"><h2>${e(group)}</h2>${items.join("")}</section>`;
  }).join("");
}

function topbar(activeSlug: string): string {
  const topLinks = [
    { label: "Start", slug: "start", active: activeSlug === "start" },
    { label: "Tour", slug: "tour", active: activeSlug === "tour" },
    {
      label: "Language",
      slug: "language",
      active: activeSlug === "language" || activeSlug.startsWith("language/"),
    },
    { label: "Compiler", slug: "compiler", active: activeSlug === "compiler" },
    { label: "Status", slug: "status", active: activeSlug === "status" },
  ];

  const navHtml = topLinks
    .map(
      (item) =>
        `<a href="${docHref(item.slug)}"${item.active ? ' data-active="true"' : ""}>${e(item.label)}</a>`,
    )
    .join("");

  return `<header class="topbar">
<div class="topbar-inner">
<div class="topbar-left">
<a class="brand" href="${BASE}/">${brandMark(26)}<span class="brand-name">A7</span></a>
<nav class="topnav" aria-label="Primary">${navHtml}</nav>
</div>
<div class="tools">
<button type="button" class="search-trigger" aria-label="Search documentation" data-search-open hidden>${icon("search", 15)}<span class="search-trigger-label">Search docs</span><kbd>Ctrl+K</kbd></button>
<div class="theme-control" role="group" aria-label="Color theme" hidden>
<button type="button" data-theme-value="system" aria-pressed="true" title="System theme" aria-label="System theme">${icon("monitor", 15)}</button>
<button type="button" data-theme-value="light" aria-pressed="false" title="Light theme" aria-label="Light theme">${icon("sun", 15)}</button>
<button type="button" data-theme-value="dark" aria-pressed="false" title="Dark theme" aria-label="Dark theme">${icon("moon", 15)}</button>
</div>
<a class="github-link" href="https://github.com/code5717/a7-py" aria-label="A7 repository on GitHub">${icon("github", 16)}<span>GitHub</span></a>
</div>
</div>
</header>`;
}

function searchDialog(): string {
  return `<dialog id="search" aria-labelledby="search-title">
<h2 id="search-title" class="sr-only">Search documentation</h2>
<div class="search-bar">
${icon("search", 18)}
<label for="search-input" class="sr-only">Search pages and sections</label>
<input id="search-input" type="search" autocomplete="off" spellcheck="false" placeholder="Search syntax, types, CLI flags, exit codes…" aria-controls="search-results">
<button data-search-close type="button" class="search-close" aria-label="Close search"><kbd>Esc</kbd></button>
</div>
<p id="search-status" role="status" aria-live="polite"></p>
<ul id="search-results" aria-label="Search results"></ul>
<p class="search-help"><span><kbd>↑</kbd><kbd>↓</kbd> Navigate</span><span><kbd>Enter</kbd> Open</span><span><kbd>Esc</kbd> Close</span></p>
</dialog>`;
}

function shell(
  doc: Doc,
  articleInner: string,
  outline: string,
  neighbors: string,
): string {
  const mobileOutline = outline
    ? `\n<details class="mobile-outline"><summary><span>On this page</span>${icon("chevronDown", 15)}</summary><nav aria-label="Page outline">${outline}</nav></details>`
    : "";
  const desktopOutline = outline
    ? `\n<aside class="page-outline"><nav aria-label="On this page"><h2>On this page</h2><div class="outline-links">${outline}</div></nav></aside>`
    : "";
  const breadcrumb = doc.slug.startsWith("language/")
    ? `<span class="meta-group">${e(doc.group)}</span><span class="meta-sep" aria-hidden="true">/</span><a class="meta-parent" href="${BASE}/language/">Language</a>`
    : `<span class="meta-group">${e(doc.group)}</span>`;
  const article = `<article><header class="article-meta"><div class="article-crumb">${breadcrumb}</div><a class="meta-md" href="${BASE}/docs/${doc.slug}.md">${icon("fileText", 14)}<span>Markdown</span></a></header>${mobileOutline}
<div class="prose">${articleInner}</div>
<nav class="pager" aria-label="Previous and next pages">${neighbors}</nav>
<footer><span class="footer-note">A7 pre-1.0 · Zig 0.17.1 target</span><div class="footer-links"><a href="${BASE}/llms.txt">llms.txt</a><a href="${BASE}/docs/manifest.json">Manifest</a><a href="${doc.sources[0]}">Edit source</a></div></footer></article>`;
  return `<div class="shell"><aside class="sidebar"><details class="navigation" open><summary><span class="nav-summary-left">${icon("menu", 16)}<span>Menu</span><span class="navigation-current">${e(doc.nav)}</span></span>${icon("chevronDown", 15)}</summary><nav aria-label="Documentation">${navigation(doc.slug)}</nav></details></aside>
<main id="main" tabindex="-1">${article}</main>${desktopOutline}</div>`;
}

function landing() {
  const destinations = [
    ["Start", "Install and run A7"],
    ["Language", "Syntax, types and memory"],
    ["Compiler", "Commands, flags and diagnostics"],
    ["Status", "Feature support and limits"],
  ];
  return `<main class="landing" id="main" tabindex="-1">
<header class="intro"><div><h1 id="a7">A7</h1><p>Explicit systems code compiled to Zig.</p></div>
<div class="get-started" id="start-in-two-minutes"><div class="ctas"><a href="${BASE}/tour/">Tour ${icon("arrowRight",16)}</a><a href="${BASE}/start/">Get started</a></div>
<div class="command"><span aria-hidden="true">$</span><code>${HERO_CLI_CMD}</code><button class="copy" data-copy-text="${HERO_CLI_CMD}" aria-label="Copy quick start command" hidden>${icon("copy",14)}${icon("check",14)}</button></div></div></header>
${renderWorkbench()}
<section class="architecture"><div class="figure-head"><h2 id="pipeline">Compiler pipeline</h2><a href="${BASE}/compiler/#pipeline">Explore modes ${icon("arrowRight",14)}</a></div>
${renderPipelineSvg(true)}</section>
<nav class="destinations" id="read-order" aria-label="Documentation sections">${destinations.map(([name,description]) =>
  `<a href="${docHref(name.toLowerCase())}"${name === "Status" ? ' id="experimental-status"' : ""}><strong>${name} ${icon("arrowRight",16)}</strong><span>${description}</span></a>`).join("")}</nav>
<footer id="public-contract"><span>A7 pre-1.0 · Zig 0.17.1 target</span><div class="footer-links" id="repository-docs"><a href="${BASE}/llms.txt">llms.txt</a><a href="${BASE}/docs/manifest.json">manifest.json</a><a href="${BASE}/docs/index.md">docs/index.md</a><a href="https://github.com/code5717/a7-py">GitHub</a></div></footer></main>`;
}

function articleVisuals(doc: Doc) {
  const slot = diagramSlots[doc.slug];
  if (!slot) return doc.html;
  const renderers = {
    pipeline: () => renderPipelineSvg(),
    slice: renderArraySliceSvg,
    lifetime: renderMemoryFlowSvg,
    status: () => renderStatusBreakdownSvg(docs.flatMap(page => page.features)),
  };
  const heading = new RegExp(`(<h2 id="${slot.heading}">[\\s\\S]*?</h2>\\n)`);
  if (!heading.test(doc.html)) throw new Error(`Missing diagram heading: ${doc.slug}#${slot.heading}`);
  return doc.html.replace(heading, match => match + renderers[slot.visual]());
}

function page(doc: Doc): string {
  const outline = doc.headings
    .filter((h) => h.level === 2 || h.level === 3)
    .map(
      (h) =>
        `<a href="#${h.id}"${h.level === 3 ? ' class="toc-sub"' : ""}>${e(h.text)}</a>`,
    )
    .join("");
  const i = docs.indexOf(doc);
  const neighbor = (d: Doc | undefined, label: string) =>
    d
      ? `<a class="pager-link" href="${docHref(d.slug)}"><small>${label === "Previous" ? icon("left", 14) : ""}<span>${label}</span>${label === "Next" ? icon("right", 14) : ""}</small><span class="pager-title">${e(d.nav)}</span></a>`
      : "<span></span>";
  const neighbors = `${neighbor(docs[i - 1], "Previous")}${neighbor(docs[i + 1], "Next")}`;
  const aliasTargets: Record<string, string> = {
    "exit-codes": "diagnostics-and-exit-codes",
    "cli-modes": "legacy-cli-modes",
    "active-priorities": "work-and-verification",
  };
  let articleHtml = articleVisuals(doc);
  for (const id of doc.aliases) {
    const mapped = aliasTargets[id];
    const target =
      mapped && doc.headings.some((h) => h.id === mapped)
        ? mapped
        : doc.headings[0].id;
    articleHtml = articleHtml.replace(
      new RegExp(`(<h[1-6] id="${target}")`),
      `<span id="${e(id)}" class="legacy-anchor" aria-hidden="true"></span>$1`,
    );
  }
  const head = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${e(doc.title)}${doc.slug === "index" ? "" : " · A7"}</title><meta name="description" content="${e(doc.summary)}">
<meta name="color-scheme" content="light dark"><meta name="theme-color" content="#fcfbf9" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#111214" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="${e(doc.title)}"><meta property="og:description" content="${e(doc.summary)}"><meta property="og:type" content="website"><meta property="og:url" content="${ORIGIN + docHref(doc.slug).slice(BASE.length)}"><meta name="twitter:card" content="summary">
<link rel="canonical" href="${ORIGIN + docHref(doc.slug).slice(BASE.length)}"><link rel="alternate" type="text/markdown" href="${BASE}/docs/${doc.slug}.md" title="Markdown"><link rel="icon" href="${BASE}/favicon.svg">
<link rel="preload" href="${BASE}/fonts/geist-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<script>try{var t=localStorage.getItem('a7-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch{}</script>
<link rel="stylesheet" href="${BASE}/assets/site.css"></head>`;

  return `${head}<body data-slug="${e(doc.slug)}">
<a class="skip" href="#main">Skip to content</a>
${topbar(doc.slug)}
${doc.slug === "index" ? landing() : shell(doc, articleHtml, outline, neighbors)}
${searchDialog()}
<script src="${BASE}/assets/site.js" defer></script></body></html>`;
}

await rm(DIST, { recursive: true, force: true });
await cp(path.join(ROOT, "public"), DIST, { recursive: true });
await mkdir(path.join(DIST, "assets"), { recursive: true });
await cp(path.join(ROOT, "src/site.js"), path.join(DIST, "assets/site.js"));
await mkdir(path.join(DIST, "fonts"), { recursive: true });
for (const [pkg, file, target] of [
  [
    "@fontsource-variable/geist",
    "files/geist-latin-wght-normal.woff2",
    "geist-latin-wght-normal.woff2",
  ],
  [
    "@fontsource-variable/geist",
    "files/geist-latin-wght-italic.woff2",
    "geist-latin-wght-italic.woff2",
  ],
  [
    "@fontsource/jetbrains-mono",
    "files/jetbrains-mono-latin-400-normal.woff2",
    "jetbrains-mono-latin-400-normal.woff2",
  ],
  [
    "@fontsource/jetbrains-mono",
    "files/jetbrains-mono-latin-500-normal.woff2",
    "jetbrains-mono-latin-500-normal.woff2",
  ],
  [
    "@fontsource/jetbrains-mono",
    "files/jetbrains-mono-latin-600-normal.woff2",
    "jetbrains-mono-latin-600-normal.woff2",
  ],
  ["@fontsource-variable/geist", "LICENSE", "Geist-LICENSE.txt"],
  ["@fontsource/jetbrains-mono", "LICENSE", "JetBrainsMono-LICENSE.txt"],
])
  await cp(
    path.join(ROOT, "node_modules", pkg, file),
    path.join(DIST, "fonts", target),
  );
for (const doc of docs) {
  const dir = doc.slug === "index" ? DIST : path.join(DIST, doc.slug);
  await mkdir(dir, { recursive: true });
  await writeFile(path.join(dir, "index.html"), page(doc));
}
for (const [file, value] of Object.entries(exportsFor(docs)))
  await writeFile(path.join(DIST, file), value);
const search = searchEntries(docs);
await writeFile(path.join(DIST, "assets/search.json"), JSON.stringify(search));
console.log(`built ${docs.length} pages with Markdown, search, and manifest`);
