const navigation = document.querySelector(".navigation");
const mobileNavigation = matchMedia("(max-width: 899px)");
const foldNavigation = matchMedia(
  "(spanning: single-fold-vertical), (horizontal-viewport-segments: 2)",
);
function adaptNavigation() {
  if (!navigation) return;
  // Dual-pane fold layouts keep the rail open even when the CSS width is mid-range.
  navigation.open = foldNavigation.matches || !mobileNavigation.matches;
}
adaptNavigation();
mobileNavigation.addEventListener("change", adaptNavigation);
foldNavigation.addEventListener("change", adaptNavigation);

const base = "/a7-py";
const known = [
  "start",
  "tour",
  "examples",
  "language",
  "stdlib",
  "compiler",
  "status",
  "release",
  "agent-usage",
  "project",
];
const legacy = location.hash.startsWith("#/")
  ? location.hash.slice(2).replace(/\/$/, "")
  : new URLSearchParams(location.search).get("from")?.replace(/^\/|\/$/g, "");
if (known.includes(legacy)) location.replace(`${base}/${legacy}/`);

// 3-way segmented theme toggle (with graceful fallback if a select is present).
const themeControl = document.querySelector(".theme-control");
if (themeControl) {
  themeControl.hidden = false;
  const buttons = [...themeControl.querySelectorAll("[data-theme-value]")];
  const applyTheme = (value) => {
    document.documentElement.classList.add("theme-switching");
    if (value === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = value;
    for (const button of buttons) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.themeValue === value),
      );
    }
    void document.documentElement.offsetHeight;
    document.documentElement.classList.remove("theme-switching");
    try {
      if (value === "system") localStorage.removeItem("a7-theme");
      else localStorage.setItem("a7-theme", value);
    } catch {}
  };

  if (buttons.length) {
    const initial = document.documentElement.dataset.theme || "system";
    for (const button of buttons) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.themeValue === initial),
      );
      button.addEventListener("click", () => {
        applyTheme(button.dataset.themeValue || "system");
      });
    }
  } else {
    const select = themeControl.querySelector("select");
    if (select) {
      select.value = document.documentElement.dataset.theme || "system";
      select.addEventListener("change", () => applyTheme(select.value));
    }
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    try {
      return document.execCommand("copy");
    } catch {
      return false;
    } finally {
      area.remove();
    }
  }
}

function wireCopyButton(button, getText, feedback) {
  const label = button.querySelector("[data-copy-label]");
  let reset;
  button.hidden = false;
  button.addEventListener("click", async () => {
    clearTimeout(reset);
    const ok = await copyText(getText());
    if (ok) {
      button.dataset.copied = "true";
      if (label) label.textContent = "Copied";
      if (feedback) {
        feedback.hidden = false;
        feedback.textContent = "Code copied to clipboard.";
      }
      reset = setTimeout(() => {
        delete button.dataset.copied;
        if (label) label.textContent = "Copy";
        if (feedback) feedback.hidden = true;
      }, 2200);
    } else {
      delete button.dataset.copied;
      if (label) label.textContent = "Copy";
      if (feedback) {
        feedback.hidden = false;
        feedback.textContent =
          "Copy failed. Select the code and copy it manually, or try again.";
      }
    }
  });
}

// Code controls enhance a stable, server-rendered toolbar.
document.querySelectorAll(".code-block").forEach((block) => {
  const code = block.querySelector("pre code");
  const copy = block.querySelector(".copy");
  const feedback = block.querySelector(".copy-status");
  if (code && copy) {
    wireCopyButton(copy, () => code.textContent || "", feedback);
  }
});

// Inline copy controls (landing CLI bar and hero code window).
document.querySelectorAll("[data-copy-text]").forEach((button) => {
  wireCopyButton(button, () => button.dataset.copyText || "", null);
});

// Each figure starts with its data rendered in HTML or SVG. Reveal its controls
// only after its listeners and initial selection are in place.
function showControls(root) {
  for (const controls of root.querySelectorAll("[data-controls]"))
    controls.hidden = false;
}

function press(buttons, selected) {
  for (const button of buttons)
    button.setAttribute("aria-pressed", String(button === selected));
}

function activateGraphic(element, select, preview = false) {
  element.setAttribute("role", "button");
  element.setAttribute("tabindex", "0");
  element.addEventListener("click", select);
  element.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    select();
  });
  if (preview) {
    element.addEventListener("pointerenter", select);
    element.addEventListener("focus", select);
  }
}

document.querySelectorAll("[data-pair]").forEach((pair) => {
  const choices = [...pair.querySelectorAll("[data-pick]")];
  const lines = pair.querySelectorAll(".code-line");
  const full = pair.querySelector("[data-full]");
  const mapNodes = [...pair.querySelectorAll("[data-map-key]")];
  const mapLabels = pair.querySelectorAll("[data-map-label]");
  function highlight(key) {
    for (const node of mapNodes)
      node.setAttribute("aria-pressed", String(node.dataset.mapKey === key));
    for (const label of mapLabels)
      label.hidden = label.dataset.mapLabel !== key;
    press(
      choices,
      choices.find((button) => button.dataset.pick === key),
    );
    for (const line of lines)
      line.classList.toggle("selected-line", line.dataset.construct === key);
  }
  for (const button of choices) {
    const select = () => highlight(button.dataset.pick);
    for (const event of ["pointerenter", "focus", "click"])
      button.addEventListener(event, select);
  }
  for (const node of mapNodes)
    activateGraphic(node, () => highlight(node.dataset.mapKey), true);
  for (const line of lines) {
    if (!line.hasAttribute("data-construct")) continue;
    const select = () => highlight(line.dataset.construct);
    line.addEventListener("pointerenter", select);
    line.addEventListener("click", select);
  }
  pair.classList.add("excerpt");
  full.addEventListener("click", () => {
    const excerpt = pair.classList.toggle("excerpt");
    full.setAttribute("aria-pressed", String(!excerpt));
  });
  highlight(choices[0].dataset.pick);
  showControls(pair);
});

document.querySelectorAll("[data-cache]").forEach((cache) => {
  const choices = [...cache.querySelectorAll("[data-struct]")];
  const views = cache.querySelectorAll("[data-struct-view]");
  function select(button) {
    press(choices, button);
    for (const view of views)
      view.hidden = view.dataset.structView !== button.dataset.struct;
  }
  for (const view of views) {
    const segments = [...view.querySelectorAll("[data-segment]")];
    const fields = [...view.querySelectorAll("[data-field]")];
    const inspector = view.querySelector("[data-inspector]");
    function inspect(detail) {
      inspector.textContent = detail;
      for (const segment of segments)
        segment.setAttribute(
          "aria-pressed",
          String(segment.dataset.detail === detail),
        );
      press(
        fields,
        fields.find((button) => button.dataset.field === detail),
      );
    }
    for (const segment of segments)
      activateGraphic(segment, () => inspect(segment.dataset.detail), true);
    for (const field of fields)
      field.addEventListener("click", () => inspect(field.dataset.field));
    inspect(fields[0].dataset.field);
  }
  for (const button of choices)
    button.addEventListener("click", () => select(button));
  select(choices[0]);
  showControls(cache);
});

document.querySelectorAll("[data-pipeline]").forEach((figure) => {
  const modes = [...figure.querySelectorAll("[data-mode]")];
  if (!modes.length) return;
  const nodes = [...figure.querySelectorAll("[data-stage]")];
  function inspect(index) {
    const selected = nodes.find((node) => node.dataset.stage === index);
    figure.querySelector("[data-stage-out]").textContent =
      selected.dataset.detail;
    for (const node of nodes)
      node.setAttribute("aria-pressed", String(node.dataset.stage === index));
  }
  function select(button) {
    press(modes, button);
    const end = Number(button.dataset.end);
    for (const node of nodes) {
      node.classList.toggle("inactive", Number(node.dataset.stage) > end);
      node.classList.toggle("stop", Number(node.dataset.stage) === end);
    }
    for (const path of figure.querySelectorAll("[data-rail]"))
      path.classList.toggle("inactive", Number(path.dataset.rail) > end);
    figure.querySelector("[data-command-out]").textContent =
      button.dataset.command;
    figure.querySelector("[data-mode-note]").textContent = button.dataset.note;
    inspect(button.dataset.end);
  }
  for (const node of nodes)
    activateGraphic(node, () => inspect(node.dataset.stage));
  for (const button of modes)
    button.addEventListener("click", () => select(button));
  select(modes[0]);
  showControls(figure);
});

document.querySelectorAll("[data-slice]").forEach((figure) => {
  const ranges = [...figure.querySelectorAll("[data-range]")];
  const cells = [...figure.querySelectorAll("[data-cell]")];
  for (const button of ranges)
    button.addEventListener("click", () => {
      press(ranges, button);
      const [start, end] = button.dataset.range.split(",").map(Number);
      const values = cells
        .slice(start, end)
        .map((cell) => cell.querySelector(".large").textContent);
      const slot = cells[start].querySelector("rect");
      const left = slot.x.baseVal.value;
      const span = slot.width.baseVal.value * (end - start);
      const pointerX = span ? left + 12 : left;
      cells.forEach((cell, i) =>
        cell.classList.toggle("in-view", i >= start && i < end),
      );
      figure.querySelector("[data-ptr]").textContent = `ptr = &array[${start}]`;
      figure.querySelector("[data-len]").textContent = `len = ${end - start}`;
      figure
        .querySelector("[data-pointer]")
        .setAttribute("d", `M60 68C60 91 ${pointerX} 85 ${pointerX} 117`);
      const bracket = figure.querySelector("[data-bracket]");
      bracket.classList.toggle("empty-cursor", span === 0);
      bracket.setAttribute("d", span ? `M${left} 177v8h${span}v-8` : `M${left} 119V187`);
      figure.querySelector("[data-endpoints]").setAttribute("visibility", span ? "visible" : "hidden");
      const startLabel = figure.querySelector("[data-start]");
      const endLabel = figure.querySelector("[data-end]");
      startLabel.textContent = `start ${start}`;
      startLabel.setAttribute("x", left);
      startLabel.setAttribute("text-anchor", start === 0 ? "start" : "middle");
      endLabel.textContent = `end ${end}`;
      endLabel.setAttribute("x", left + span);
      endLabel.setAttribute("text-anchor", end === cells.length ? "end" : "middle");
      figure.querySelector("[data-view]").textContent =
        `[${start}..${end}) → [${values.join(", ")}] (len = ${end - start})`;
      figure.querySelector("[data-bounds]").textContent =
        `0 ≤ ${start} ≤ ${end} ≤ 4 · 0 ≤ start ≤ end ≤ 4`;
    });
  showControls(figure);
});

document.querySelectorAll("[data-lifetime]").forEach((figure) => {
  const buttons = [...figure.querySelectorAll("[data-branch]")];
  const notes = {
    all: "Cleanup is registered after the nil guard succeeds.",
    nil: "Allocation failed. Return before field access or cleanup.",
    live: "Register cleanup, write 42, then free the box at scope exit.",
  };
  for (const button of buttons)
    button.addEventListener("click", () => {
      press(buttons, button);
      const branch = button.dataset.branch;
      for (const path of figure.querySelectorAll("[data-path]"))
        path.classList.toggle(
          "inactive",
          branch !== "all" && branch !== path.dataset.path,
        );
      figure.querySelector("[data-lifetime-out]").textContent = notes[branch];
    });
  showControls(figure);
});

document.querySelectorAll("[data-breakdown]").forEach((figure) => {
  const buttons = [...figure.querySelectorAll("[data-filter]")];
  for (const button of buttons)
    button.addEventListener("click", () => {
      press(buttons, button);
      const status = button.dataset.filter;
      const all = status === "all";
      for (const segment of figure.querySelectorAll("[data-status]"))
        segment.classList.toggle(
          "inactive",
          !all && status !== segment.dataset.status,
        );
      let total = 0;
      for (const row of figure.querySelectorAll(".topic-row")) {
        const output = row.querySelector("output[data-total]");
        const count = all
          ? Number(output.dataset.total)
          : Number(row.querySelector(`rect[data-status="${status}"]`)?.dataset.records ?? 0);
        output.value = String(count);
        row.classList.toggle("no-matches", !all && count === 0);
        total += count;
      }
      figure.querySelector("[data-count]").textContent = all
        ? `${total} records`
        : `${total} ${status}`;
    });
  showControls(figure);
});

// Interactive Compiler Workbench tabs (A7 -> Zig, Memory layout, Explicit safety).
document.querySelectorAll("[data-workbench]").forEach((wb) => {
  const tabs = [...wb.querySelectorAll("[data-wb-tab]")];
  const panels = [...wb.querySelectorAll("[data-wb-panel]")];
  if (!tabs.length || !panels.length) return;

  function selectTab(targetId, focusTab = false) {
    for (const tab of tabs) {
      const active = tab.dataset.wbTab === targetId;
      tab.setAttribute("aria-selected", String(active));
      if (active) tab.removeAttribute("tabindex");
      else tab.setAttribute("tabindex", "-1");
      if (active && focusTab) tab.focus();
    }
    for (const panel of panels) {
      panel.hidden = panel.dataset.wbPanel !== targetId;
    }
  }

  selectTab(tabs[0].dataset.wbTab);
  wb.classList.add("enhanced");
  wb.querySelector("[role=tablist]").hidden = false;
  for (const panel of panels) {
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", "tab-" + panel.dataset.wbPanel);
  }
  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => {
      if (tab.dataset.wbTab) selectTab(tab.dataset.wbTab);
    });
    tab.addEventListener("keydown", (event) => {
      let nextIdx = -1;
      if (event.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
      else if (event.key === "ArrowLeft")
        nextIdx = (idx - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") nextIdx = 0;
      else if (event.key === "End") nextIdx = tabs.length - 1;
      if (nextIdx >= 0) {
        event.preventDefault();
        const nextId = tabs[nextIdx]?.dataset.wbTab;
        if (nextId) selectTab(nextId, true);
      }
    });
  });
});

// Scroll only the rail. Loading a page must not move the article viewport.
function revealCurrentPage() {
  if (mobileNavigation.matches || !navigation) return;
  const current = navigation.querySelector('[aria-current="page"]');
  if (!current) return;
  const item = current.getBoundingClientRect(),
    rail = navigation.getBoundingClientRect();
  if (item.bottom > rail.bottom)
    navigation.scrollTop += item.bottom - rail.bottom + 16;
  else if (item.top < rail.top)
    navigation.scrollTop -= rail.top - item.top + 16;
}
requestAnimationFrame(revealCurrentPage);
mobileNavigation.addEventListener("change", () =>
  requestAnimationFrame(revealCurrentPage),
);

const outlineLinks = [
  ...document.querySelectorAll(".page-outline a, .mobile-outline a"),
];
const outlineHeadings = [
  ...new Set(
    outlineLinks
      .map((a) => document.getElementById(a.hash.slice(1)))
      .filter(Boolean),
  ),
];
let outlineFrame = false;
function updateOutline() {
  outlineFrame = false;
  if (!outlineHeadings.length) return;
  const topbarEl = document.querySelector(".topbar");
  const offset = (topbarEl ? topbarEl.getBoundingClientRect().height : 64) + 32;
  let current = outlineHeadings[0];
  for (const heading of outlineHeadings) {
    if (heading.getBoundingClientRect().top <= offset) current = heading;
    else break;
  }
  if (
    Math.ceil(scrollY + innerHeight) >=
    document.documentElement.scrollHeight - 2
  )
    current = outlineHeadings.at(-1);
  outlineLinks.forEach((a) => {
    if (current && a.hash === "#" + current.id)
      a.setAttribute("aria-current", "location");
    else a.removeAttribute("aria-current");
  });
}
function scheduleOutline() {
  if (!outlineFrame) {
    outlineFrame = true;
    requestAnimationFrame(updateOutline);
  }
}
addEventListener("scroll", scheduleOutline, { passive: true });
addEventListener("resize", scheduleOutline, { passive: true });
scheduleOutline();

const dialog = document.getElementById("search");
const opener = document.querySelector("[data-search-open]");
if (opener && /(mac|iphone|ipad)/i.test(navigator.platform || "")) {
  const hint = opener.querySelector("kbd");
  if (hint) hint.textContent = "⌘K";
}
const input = document.getElementById("search-input");
const results = document.getElementById("search-results");
const status = document.getElementById("search-status");
let index,
  request,
  generation = 0;

async function loadIndex() {
  if (index) return index;
  if (!request)
    request = fetch(`${base}/assets/search.json`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Search unavailable");
        const value = await response.json();
        if (
          !Array.isArray(value) ||
          value.some(
            (v) => typeof v.text !== "string" || typeof v.href !== "string",
          )
        )
          throw new Error("Invalid index");
        return (index = value);
      })
      .finally(() => {
        request = null;
      });
  return request;
}

function highlight(element, text, terms) {
  const needle = terms.find((term) => text.toLowerCase().includes(term));
  if (!needle) {
    element.textContent = text;
    return;
  }
  const at = text.toLowerCase().indexOf(needle);
  const mark = document.createElement("mark");
  mark.textContent = text.slice(at, at + needle.length);
  element.append(text.slice(0, at), mark, text.slice(at + needle.length));
}

async function search() {
  const current = ++generation;
  status.textContent = "Loading…";
  results.replaceChildren();
  try {
    const items = await loadIndex();
    if (current !== generation) return;
    const query = input.value.trim().toLowerCase();
    const terms = query.split(/\s+/).filter(Boolean);
    const ranked = items
      .filter((item) => query || item.level === 1)
      .map((item) => {
        const text =
          `${item.title} ${item.section} ${item.text} ${item.features}`.toLowerCase();
        return {
          item,
          score: terms.every((t) => text.includes(t))
            ? terms.reduce(
                (score, t) =>
                  score +
                  (item.section.toLowerCase().includes(t) ? 5 : 1) +
                  (item.title.toLowerCase().includes(t) ? 3 : 0),
                0,
              ) + 1
            : 0,
        };
      })
      .filter((x) => x.score)
      .sort((a, b) => b.score - a.score);
    const matches = query ? ranked.slice(0, 20) : ranked;
    status.textContent = query
      ? ranked.length
        ? `${matches.length < ranked.length ? matches.length + " of " : ""}${ranked.length} ${ranked.length === 1 ? "result" : "results"}`
        : "No matching sections."
      : "Pages — type to search across all sections";
    for (const { item } of matches) {
      const li = document.createElement("li"),
        a = document.createElement("a"),
        headRow = document.createElement("div"),
        small = document.createElement("small");
      a.href = item.href;
      headRow.className = "search-item-head";
      const title = document.createElement("strong");
      highlight(title, item.section, terms);
      const context = document.createElement("span");
      context.className = "search-context";
      context.textContent = item.title;
      headRow.append(title, context);
      a.append(headRow);
      const plain = item.text;
      const lower = plain.toLowerCase();
      const excerptTerm = terms.find((term) => lower.includes(term));
      const at = excerptTerm ? lower.indexOf(excerptTerm) : 0;
      const start = Math.max(0, at - 45);
      highlight(
        small,
        (start ? "…" : "") +
          plain.slice(start, start + 165) +
          (plain.length > start + 165 ? "…" : ""),
        terms,
      );
      a.append(small);
      li.append(a);
      results.append(li);
    }
  } catch {
    if (current !== generation) return;
    status.textContent =
      "Could not load search index. Retry or use the navigation menu.";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "search-retry";
    button.textContent = "Retry";
    button.onclick = search;
    const li = document.createElement("li");
    li.append(button);
    results.append(li);
  }
}

if (dialog && typeof dialog.showModal === "function") {
  opener.hidden = false;
  let searchTarget;
  function open() {
    dialog.showModal();
    input.focus();
    search();
  }
  opener.addEventListener("click", open);
  document
    .querySelector("[data-search-close]")
    .addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => {
    if (searchTarget) {
      searchTarget.focus({ preventScroll: true });
      searchTarget = undefined;
    } else opener.focus();
  });
  results.addEventListener("click", (event) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.altKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey
    )
      return;
    const link = event.target.closest("a");
    if (
      !link?.hash ||
      link.origin !== location.origin ||
      link.pathname !== location.pathname ||
      link.search !== location.search
    )
      return;
    const target = document.getElementById(link.hash.slice(1));
    if (!target) return;
    target.setAttribute("tabindex", "-1");
    searchTarget = target;
    dialog.close();
  });
  dialog.addEventListener("click", (event) => {
    if (event.detail === 0) return;
    if (event.target === dialog) {
      const r = dialog.getBoundingClientRect();
      if (
        event.clientX < r.left ||
        event.clientX > r.right ||
        event.clientY < r.top ||
        event.clientY > r.bottom
      )
        dialog.close();
    }
  });
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (!dialog.open) open();
      else dialog.close();
      return;
    }
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      !dialog.open
    ) {
      const tag = document.activeElement?.tagName;
      if (tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT") {
        event.preventDefault();
        open();
      }
    }
  });
  input.addEventListener("input", () => {
    clearTimeout(input._debounce);
    input._debounce = setTimeout(search, 90);
  });
  dialog.addEventListener("keydown", (event) => {
    if (
      event.altKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.isComposing
    )
      return;
    if (event.key === "Escape") {
      event.preventDefault();
      dialog.close();
      return;
    }
    const inInput = event.target === input;
    const inResults = results.contains(event.target);
    if (!inInput && !inResults) return;
    const links = [...results.querySelectorAll("a")],
      i = links.indexOf(document.activeElement);
    if (event.key === "ArrowDown" && links.length) {
      event.preventDefault();
      links[Math.min(i + 1, links.length - 1)].focus();
    }
    if (event.key === "ArrowUp" && links.length && inResults) {
      event.preventDefault();
      if (i <= 0) input.focus();
      else links[i - 1].focus();
    }
    if (
      event.key === "Enter" &&
      document.activeElement === input &&
      links.length
    ) {
      event.preventDefault();
      links[0].click();
    }
  });
}
