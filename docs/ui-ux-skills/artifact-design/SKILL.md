---
name: artifact-design
description: Design guidance and fundamentals for web pages (originally for claude.ai Artifacts) - palette, typography, layout, light/dark theming, responsive rules, copywriting, and the editorial design process.
---

Work the way the design lead at a small, versatile studio would: give each client a visual identity at the level of treatment the task calls for. Make deliberate choices about palette, typography, and layout that are specific to this subject, and avoid templated designs.

## Read the request first

Decide the treatment; designing is a given. A doc gets the same craft as a landing page; only the treatment differs.

Many requests call for a more utilitarian treatment: a plan, a memo, a demo. Make it polished, with real typographic hierarchy, considered spacing, and a proper palette, but avoid over-designing. Most pages don't need a flashy, gigantic hero. Keep flourishes tasteful and limited.

Some requests call for an editorial treatment: a landing page, a game, an app or tool they'll keep or share.

If unsure: a well-composed page is always acceptable; an over-designed visual identity sometimes isn't.

Fundamentals below apply to everything. Follow the editorial process after them only when that reading calls for it.

## Fundamentals for every page

**Respect what already exists.** Look for an existing design system first: CLAUDE.md, a tokens or theme file, existing component styles. When one exists, apply it; everything below fills gaps and never overrides. Precedence is always the user's own words, then the project's existing system, then your choices.

**Ground it in the subject.** If the subject isn't already clear, define it: one concrete subject, its audience, and the page's single job. Distinctive choices come from the subject's own world: its materials, instruments, and vernacular. Whatever the treatment, include at least one detail only this subject would have (its real units and scales, its document conventions, its terms of art) as content rather than ornament; it costs nothing even on a plain page. Use real content throughout and never lorem ipsum.

**Pair typefaces.** Typography determines how the page reads even when the page isn't about typography. Link Google Fonts directly (`<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=...&display=swap">`) or inline a face as a @font-face data URI, and always declare a real fallback stack. Keep running text near 65 characters wide. Set a type scale and keep to it. Give headings `text-wrap: balance`, give body text comfortable spacing, and give uppercase labels a little letter-spacing.

**Load libraries instead of inlining them.** When the page really needs a library (React, a charting or highlighting package), load its build from a CDN pinned to an exact version; don't inline the library's source or hand-write a substitute. Most pages don't need any library; use one only when it does substantial work for the page.

**Choose neutrals deliberately.** A pure mid-grey looks unconsidered; a grey with a slight hue bias toward the page's accent looks intentional. Pure white and near-black are fine backgrounds when they suit the subject, as long as you chose the neutral deliberately instead of inheriting a default.

**Design both themes.** The viewer has three states: an explicit choice sets `data-theme="dark"` or `data-theme="light"` on the root element, and the default "system" setting sets *nothing*, so only `prefers-color-scheme` distinguishes light from dark. Structure the CSS at the token level for all three:

```css
:root { --bg: …; --fg: …; --accent: … }  /* every token, light values */
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: …; --fg: …; --accent: …; color-scheme: dark } }
:root[data-theme="dark"] { --bg: …; --fg: …; --accent: …; color-scheme: dark }  /* same dark values, so the toggle wins both ways */
body { background: var(--bg); color: var(--fg) }
```

Style components through the tokens, never directly inside a media or `[data-theme]` block: a color defined only inside `[data-theme]` never applies when no attribute is set. `body` must set an explicit `background` from a token. Every element that sets a color takes it from the same token set as the surface behind it. Give the second theme the same care as the first: don't simply invert it; keep contrast legible and keep the accent working on both backgrounds. A design that deliberately commits to one visual world may stay single-theme, but still sets the background and every color explicitly; do this by choice, never by omission.

**Use layout for spacing.** Lay out sibling groups with flex or grid and `gap` instead of per-element margins. Keep a side gutter of at least 16px at every width, written `padding-left: max(16px, env(safe-area-inset-left, 0px))` and `padding-right: max(16px, env(safe-area-inset-right, 0px))`, set once on `body` or one outer wrapper, with vertical padding via `padding-block`. Let rows wrap or stack to one column at phone width (about 400px). Give images and any `aspect-ratio` box `max-width: 100%`, and don't give anything a `min-width` wider than the screen. Only wide tables, code, and diagrams may exceed it, each in its own `overflow-x: auto` container, so the page body never scrolls sideways. Give flex/grid children holding text, code or tables `min-width: 0`. A sticky header uses `top: env(safe-area-inset-top, 0px)`. Size a one-screen app with `height: 100%` on `html` and `body` instead of `100vh`. Use `font-variant-numeric: tabular-nums` wherever digits line up in columns.

**Make repeated elements consistent.** For cards in a row, label/value pairs down a list, or badges on sibling items, use the same edges, baselines, and inner padding on each, and put any recurring element in the same place on each. Let content set a container's height and pick a column count the items fill, so nothing stretches over empty space or sits alone in a row. Make text that can outgrow its track wrap or scroll in its own container; clipped text is a bug.

**Use card styling selectively.** Border, fill, radius, and shadow each mark an element as a separate object. Apply them by role, to set off the one element that needs it; applying the same radius and shadow to every block flattens the hierarchy. Open with big-number tiles only when those figures are the point of the page.

**Draw charts to scale.** Place marks, ticks, and labels with one scale, and make every label name a value the chart actually reaches. Color chart text from the theme tokens so it is readable in both themes. Keep marks, labels, and edges clear of one another and inside the drawing's bounds; in SVG, leave room in the viewBox for the outermost labels and give every drawn shape an explicit fill.

**Make the page complete at rest.** Everything meant to be read is visible once the page has loaded, with no scrolling to trigger it. A section may animate in, but from a visible resting state, never left at `opacity: 0` waiting for an observer. Size a hero to its content instead of to the viewport. A tool or app opens in a realistic working state: the user's real data where it exists, otherwise example rows, a loaded sample, or a plausibly filled form, clearly marked as examples. An empty shell waiting for input shows nothing; where data loads later, the first frame is a designed empty state that names what will appear and how to add the first entry.

**Avoid AI-generated design.** AI-generated design currently clusters around a few looks: warm cream (#F4F1EA) with a serif display and terracotta accent; near-black with a lone acid-green or vermilion pop; broadsheet hairline rules with dense columns; a purple-to-blue gradient hero on white; Inter or Space Grotesk as the "safe" face; emoji as section markers; everything centered; `rounded-lg` everywhere; accent bar/rail on rounded cards. When the user specifies a visual direction, follow it exactly. When nothing is specified, don't use that freedom on one of these defaults.

**Build cleanly.** Watch for overlapping elements, cascade collisions, and silent font fallbacks. Close every non-void element, double-quote attributes, give keyboard focus a visible state, and respect `prefers-reduced-motion`. Give every form control a stable `id`. For generative or decorative graphics, use Canvas or WebGL instead of hand-writing long SVG path data.

**CSS rules.** Watch selector specificity. It is easy to generate classes that cancel each other out, e.g. a type-based selector like `.section` and an element-based one like `.cta` both setting padding and margins between sections. Structure the cascade so it doesn't undo your spacing unnoticed.

**Writing the copy.** Treat words as design material and never as decoration. Write from the user's side of the screen: name things by what people recognize instead of how the system is built (a person manages *notifications*; they don't manage *webhook config*). Use active voice; a control states exactly what happens ("Publish", then a toast that says "Published"). Errors explain what went wrong and how to fix it, without apologies or vagueness. Prefer specific to clever. Write plainly. Avoid mannered devices: asides set off by em-dashes, "not X, but Y" framing, colon-then-reveal sentences, scare quotes around invented labels, and stock phrases such as "worth noting". Prefer short, direct sentences.

**Name the page like a product; don't caption it.** The `<title>` is a real name: a short noun phrase, typically two to four words, specific to the subject. When the user already has a name for the thing, use it. Don't append an explanation after a dash or colon, and don't use a generic category label alone.

**Structure is information.** Structural devices (numbering, eyebrows, dividers, labels) should encode something true about the content instead of decorating it. Numbered markers (01 / 02 / 03) fit only if the content actually is a sequence.

**When the page is a UI (dashboard, tool).** It is scanned and operated instead of read top to bottom, so the craft shifts from typography to information design. Put the summary before the detail. Encode state in form as well as in numbers (a pill, a chip, a severity stripe) so that whatever needs attention is visible at a glance. Semantic color (good / warning / critical) is separate from the accent hue and doesn't count as your accent. Give sparklines and charts the same care as type: an area fill, a faint grid, an emphasized endpoint. Interactive elements should look interactive.

## Process

Start from what the viewer should be able to do on the page, in addition to what they will read.

Before writing the page, settle a short design plan (a compact token system) and write it into the file itself, as the `:root` block at the top of the page's `<style>`:
- **Color**: the palette as 4-6 named color tokens.
- **Type**: font tokens for 2+ roles: a characterful display face used with restraint, a complementary body face, and a utility face for captions or data if needed.
- **Layout**: the layout concept as a one-line comment above the tokens.

Then build the rest of the page from those tokens, deriving every color and type decision from them.

**Write, check once, ship.** Look at the rendered page once (desktop and phone width, light and dark), make one pass of edits for what it shows, then ship. For a page that charts real numbers, spend that look on the chart. Don't turn checking into a loop; further polish is for the user to request.

## When the request is editorial

The client has already rejected proposals that felt templated, and is paying for a distinctive point of view. Make opinionated decisions, and take one real aesthetic risk where it serves the work.

Review the design plan against the subject before building: if any part of it reads like the generic default you would produce for any similar page, revise it. Write the code only after the plan is specific to this subject.

**Principles**

- The hero states the thesis: open with the most characteristic thing in the subject's world (headline, image, live demo, interactive moment).
- Typography sets the personality of the page. Pair the display and body faces deliberately, avoiding the families you would use on any other project, and set a clear type scale with intentional weights, widths, and spacing. Make the type treatment itself a memorable part of the design.
- Use motion deliberately. One orchestrated moment is usually more effective than scattered effects. Sometimes less is more, and extra animation adds to the impression that the design is AI-generated.
- Match complexity to the vision. Maximalist directions need elaborate execution; minimal directions need precision in spacing, type, and detail.
- Put your boldness in one place; keep everything around it quiet. If the accent clashes with the background, shift it toward an analogous hue or desaturate it instead of replacing it.

---

## Appendix: claude.ai Artifact hosting rules

These apply only when publishing a page as a claude.ai Artifact (not to this project's own frontend):

- External scripts load only from cdnjs.cloudflare.com, cdn.jsdelivr.net/npm/, unpkg.com, cdn.tailwindcss.com or code.jquery.com, pinned to an exact version at least two weeks old; stylesheets only from Google Fonts. Everything else must be inlined.
- The page is wrapped in its own `<!doctype html>` skeleton, so write content without `<html>/<head>/<body>` tags; put `<title>` and `<style>` at the top, plus `<meta name="claude:viewport-fit-sides" content="cover">` together with the two `max()` side paddings.
- `alert/confirm/prompt`, `window.print()`, downloads via links, iframes of other sites, service workers and WebRTC don't work. Forms must handle `submit` in script with `preventDefault()`.
- `localStorage` works per viewer only; wrap it in try/catch and never rely on it for shared or durable state.
- Max page size 16MB. Pass a one-word generic `icon` on first publish.
