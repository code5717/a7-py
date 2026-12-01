# Website design decisions

Reviewed 2026-09-19. These decisions implement the approved option 2 plan and
do not change A7 syntax or compiler behavior.

## Reading and navigation

Use a persistent navigation rail, a centered article column, and an optional
page outline. Collapse navigation into native disclosures on narrow screens so
the menu works without JavaScript. Separate the guided tour from the exhaustive
language reference, applying the [Diátaxis](https://diataxis.fr/) split between
learning and reference lookup.

The 2026-11 landing and responsive pass keeps that structure. The home route
adds a hero block (large `A7` heading, one-sentence summary, two CTAs, and a
code panel) above the shared shell. Responsive rules handle safe-area insets,
short-height viewports, local scrolling for wide tables and code blocks, and
progressive dual-pane fold layouts. Fold support depends on the CSS APIs a
browser exposes; record simulations separately from physical device runs.

No option 2 concept image was found in the repository. The written plan governs
the docs shell, and `site-responsive-redesign.md` (approach 3) governs the
landing hero and responsive additions. Existing screenshots in
`docs/audits/2026-09-19/browser/` record the earlier site, not acceptance of
this rebuild.

The 2026-12-01 review found that the landing code panel pushed quick-start
commands below the fold and that mobile navigation filled too much of the
opening screen. The landing panel now sizes to its content, and mobile layouts
tighten disclosure spacing. Search closes when an on-page result is chosen and
focuses that heading; Escape and Close return focus to the Search button.

## Typography

Use Inter Variable for prose and navigation, and JetBrains Mono for code and
terminal commands. Inter supplies optical sizing and tabular figures, while
JetBrains Mono prioritizes code legibility. Neither choice proves faster reading
for every user, as [Adobe Research](https://research.adobe.com/publication/towards-individuated-reading-experiences-different-fonts-increase-reading-speed-for-different-individuals/)
measured wide individual variation across fonts.

- [Inter documentation and licenses](https://rsms.me/inter/)
- [JetBrains Mono documentation](https://www.jetbrains.com/lp/mono/)

Self-host pinned WOFF2 files with their license notices. Use `font-display: swap`,
preload only the primary prose font, and test with fonts blocked. Excessive
preloading competes for bandwidth without replacing actual page measurement
([web.dev font guidance](https://web.dev/articles/font-best-practices)).

Set body copy to `1.0625rem` (`1.65` line height) with prose width near `65ch`,
and code to `0.9375rem` (`1.6` line height) with ligatures disabled so operators
stay literal.

## Contrast and interaction

Use neutral light and dark backgrounds with restrained red links. Underline
article links and show clear focus outlines. Status badges must print
`supported`, `limited`, `unavailable`, `planned`, or `unverified` in text rather
than relying on color alone. Check rendered surfaces against
[WCAG contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
and [use-of-color guidance](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html).

Test reflow at `320px` width and enlarged text. Keep wide code and tables inside
local overflow containers, and test spacing overrides for clipped or overlapping
text ([WCAG reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)
and [text spacing](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html)).
A passing viewport sweep does not replace full accessibility testing.

## Diagrams

Simple compiler and memory flows use semantic HTML with visible labels and
equivalent plain text ([W3C complex-image guidance](https://www.w3.org/WAI/tutorials/images/complex/)).
Do not invent performance charts or completion percentages.

## Agent retrieval

Keep `llms.txt` a concise grouped Markdown index for selective retrieval, with
`llms-full.txt` available when consumers need the full corpus. Each page has a
Markdown twin, and `manifest.json` records features, status qualifications,
evidence links, and a documentation SHA-256 digest (not a correctness proof).

The [llms.txt proposal](https://llmstxt.org/) (currently labeled v2) is a
discovery convention whose adoption varies by client. Keep URLs and standard
Markdown links stable independently of proposal changes.

## Evidence boundaries

Compiler tests cover only the behaviors they execute, and parser acceptance does
not prove native execution. Browser captures establish only the inspected
viewports and states. Record unsupported features and spec conflicts explicitly,
and separate automated checks, manual inspections, and skipped checks in every
verification report.
