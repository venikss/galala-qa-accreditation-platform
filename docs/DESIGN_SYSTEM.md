# Galala academic workspace UI patterns

Applied by the approved UI simplification on 9 November 2026. The implementation
uses existing React components, native disclosures and the installed Radix dialog.

The interface supports academic authors, independent reviewers and coordinators.
Its defining context is a faculty/program, reporting period, record/study, source
revision and independent review stage. Navigation and status must make those
distinctions visible without changing academic rules.

## Shared roles

Tokens are defined in `frontend/src/features/platform/platform.css`.

| Token | Value | Role |
| --- | --- | --- |
| `--qa-ink` | `#172c43` | Primary academic content text |
| `--qa-muted` | `#526477` | Supporting labels and context |
| `--qa-action` | `#16704b` | Primary action/background with white text |
| `--qa-navy` | `#223a6b` | University identity and course headings |
| `--qa-paper` | `#ffffff` | Working surface |
| `--qa-canvas` | `#f4f6f8` | Application background |
| `--qa-line` | `#dde5e9` | Quiet grouping boundaries |
| `--qa-selected` | `#eaf4ee` | Current destination/next-action surface |
| `--qa-focus` | `#225e9c` | Keyboard focus outline |
| `--qa-radius` | `12px` | Shared panel radius |
| `--qa-control-height` | `44px` | Preferred control/hit height |
| `--qa-space` | `8px` | Base spacing unit |

Tailwind's `galala-green` maps to the darker action green; `galala-accent` retains
the previous bright green for appropriate accents. Small white text must not be
placed on that bright accent without checking contrast.

Use the established Source Sans 3 interface family and Cairo for Arabic. Course
headings retain the existing Bree Serif style. Main headings scale between 25 and
32 px; control text is generally 14 px, supporting text 13 px. Favor weight and
space over extra decorative panels.

## Reusable structure

- **Global navigation:** My work / Academic records / Studies; Organization only
  where existing staff permissions allow it. Header utilities remain consistent
  in the course editor.
- **Workspace context:** selected period or study title, actual academic context,
  revision and state. Changing context is explicit; viewing must not create a
  workspace or choose a different source.
- **Study stage strip:** five freely navigable links plus named supporting tools.
  It expresses a journey, not a new completion gate.
- **Course context/status:** truthful return destination, course identity/period,
  original versus selected context, current save result and existing next action.
- **Disclosure:** use native `details` for supporting tools and long sections.
  Keep controls mounted so folding the UI does not discard values. Offer direct
  indexes or Expand all where users need an overview.
- **Wide editor region:** zero minimum inline size through the layout/fieldset
  chain, named focusable local scrolling area, and all original columns retained.
- **Mobile menu:** Radix dialog supplies focus containment and Escape dismissal;
  normal closing restores trigger focus, while destination actions move focus to
  the selected panel.

Save/failed/recovery, scan acceptance, document readiness, academic compliance,
blueprint approval, specification approval, complete-file approval and study
approval are separate meanings. A visual cleanup must never combine them into
one “complete” state or infer an approval from a progress percentage.
