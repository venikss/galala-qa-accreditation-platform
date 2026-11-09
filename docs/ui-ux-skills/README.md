# UI/UX skills

Design, UX and accessibility skills collected on 2026-11-09. Each folder holds a `SKILL.md` plus any reference files it uses. To let Claude Code pick a skill up automatically, copy its folder into `.claude/skills/` (this project) or `~/.claude/skills/` (all projects).

## Visual design and design systems

| Skill | Source | What it does |
|---|---|---|
| [artifact-design](artifact-design/) | Claude built-in | Palette, type, layout, light/dark theming, copy, avoiding "AI-looking" design |
| [frontend-design](frontend-design/) | anthropics/skills | Distinctive, non-generic frontend design direction |
| [theme-factory](theme-factory/) | anthropics/skills | 10 ready themes (palette + font pairings) |
| [impeccable](impeccable/) | pbakaus/impeccable | Design/critique/audit/polish commands; strong "Operate" mode for app UIs. Its setup script downloads a helper binary on first run, and `live` mode opens a browser; both are optional |
| [ui-ux-pro-max](ui-ux-pro-max/) | nextlevelbuilder/ui-ux-pro-max-skill | Searchable database of styles, palettes, fonts, UX rules (Python CLI, includes RTL support) |
| [design-system](design-system/) | nextlevelbuilder/ui-ux-pro-max-skill | Design tokens: generate and validate |
| [ui-styling](ui-styling/) | nextlevelbuilder/ui-ux-pro-max-skill | Tailwind + shadcn/ui patterns (`shadcn_add.py` installs packages if run) |
| [interface-design](interface-design/) | Dammyjay93/interface-design | Keeps design decisions in a `system.md` for consistency across sessions |
| [bencium-controlled-ux-designer](bencium-controlled-ux-designer/) | bencium | Systematic, consistent UX (good fit for admin/data apps) |
| [bencium-innovative-ux-designer](bencium-innovative-ux-designer/) | bencium | Bolder, more creative UX direction |
| [typography](typography/) | bencium | Typography rules |
| [web-typography](web-typography/) | wondelai/skills | Web typography (based on *Web Typography*) |
| [top-design](top-design/) | wondelai/skills | High-end visual design guidance |

## Reviews and audits

| Skill | Source | What it does |
|---|---|---|
| [web-design-guidelines](web-design-guidelines/) | vercel-labs/agent-skills | Reviews UI code against 100+ rules; rules saved offline in `rules.md` |
| [ux-heuristics](ux-heuristics/) | wondelai/skills | Nielsen's 10 heuristics + Krug, with severity scores |
| [refactoring-ui](refactoring-ui/) | wondelai/skills | Hierarchy, spacing, color, depth (Refactoring UI) |
| [ui-refactor](ui-refactor/) | LovroPodobnik/refactoring-ui-skill | Refactoring UI audit, shorter version |
| [design-audit](design-audit/) | bencium | Design audit checklist |
| [design-everyday-things](design-everyday-things/) | wondelai/skills | Affordances, feedback, error prevention (Don Norman) |
| [microinteractions](microinteractions/) | wondelai/skills | Toggles, loading states, validation feedback (Dan Saffer) |
| [writing-guidelines](writing-guidelines/) | vercel-labs/agent-skills | Reviews written copy and docs; rules saved offline in `rules.md` |

## Accessibility (WCAG 2.2)

From accesslint/claude-marketplace. These expect the AccessLint plugin's tools; live-page checks also use a headless Chrome. Without them they still work as checklists and guidance.

| Skill | What it does |
|---|---|
| [accessibility-audit](accessibility-audit/) | Full-site WCAG-EM audit and conformance report |
| [accessibility-scan](accessibility-scan/) | Automated scan of one page |
| [accessibility-inspect](accessibility-inspect/) | Manual keyboard, focus and screen-reader checks |
| [accessibility-fix](accessibility-fix/) | Fixes issues in source code |
| [accessibility-diff](accessibility-diff/) | Compares accessibility between branches |

## React code quality

| Skill | Source | What it does |
|---|---|---|
| [react-best-practices](react-best-practices/) | vercel-labs/agent-skills | Performance rules for React |
| [composition-patterns](composition-patterns/) | vercel-labs/agent-skills | Component architecture (compound components, etc.) |

## Charts and diagrams

| Skill | Source | What it does |
|---|---|---|
| [dataviz](dataviz/) | Claude built-in | Chart type choice, colorblind-safe palettes, dashboards |
| [artifact-diagramming](artifact-diagramming/) | Claude built-in | When and how to draw diagrams in inline SVG |

## Notes

- Licenses found in the source repos are in [_licenses/](_licenses/); some skills also carry their own `LICENSE.txt`.
- Third-party scripts were scanned but not run. Read a script before running it.
- Left out on purpose: Figma skills, Taste Skill (39 MB of 3D/landing-page effects), and mobile-, marketing- or slides-only skills.
