# UI/UX toolkit setup

Configured on 9 November 2026. The existing downloaded skill collection is documented in
[ui-ux-skills/README.md](ui-ux-skills/README.md); its original files are preserved.

## Agent skills

Thirty bundled skills are installed user-wide in `~/.codex/skills/`, with discovery
links in `~/.agents/skills/`. They cover visual design, interface design, tokens,
typography, motion, UX review, React patterns, charts, copy, and accessibility.
The installer normalizes folder names to each skill's declared name, preserves
licenses, moves unsupported frontmatter fields into metadata, and fixes the
UI/UX Pro Max Python command paths in installed copies. It refuses to overwrite
modified entrypoints. Installation hashes are recorded locally in
`var/ui-ux-skills-installation.json`.

Recreate the bundled installation with the project Python environment:

```sh
.venv/bin/python scripts/install_ui_ux_skills.py
```

Four additional skills were downloaded with the built-in skill installer:

- [playwright](https://github.com/openai/skills/tree/main/skills/.curated/playwright)
- [playwright-interactive](https://github.com/openai/skills/tree/main/skills/.curated/playwright-interactive)
- [screenshot](https://github.com/openai/skills/tree/main/skills/.curated/screenshot)
- [webapp-testing](https://github.com/anthropics/skills/tree/main/skills/webapp-testing)

New skills are available on the next turn. Examples: `$interface-design`,
`$ui-ux-pro-max`, `$vercel-react-best-practices`, and `$impeccable`.
UI/UX Pro Max's local search and Impeccable's checksum-verified engine were smoke-tested.
No Impeccable hooks were registered.

The five `accessibility-*` imports describe AccessLint and Chrome DevTools
workflows. Their named MCP tools are not connected in this session. Installed
entrypoints explain the available Playwright/axe alternative; this does not
make the original MCP tools available. Automated checks cover only a subset
of accessibility requirements, so manual keyboard, screen-reader, and visual
review remains necessary for a full assessment.

## Frontend libraries

The project uses React 18, Vite 8 and Tailwind 4. The following additions fit
that stack:

| Capability | Library/setup |
| --- | --- |
| Accessible control primitives, focus management, direction | [Radix UI](https://www.radix-ui.com/primitives/docs/overview/introduction) |
| Conditional styles and component variants | `clsx`, `tailwind-merge`, `class-variance-authority` |
| Animation with reduced motion support | [Motion](https://motion.dev/docs/react) |
| Charts | [Recharts](https://recharts.github.io/en-US/guide/installation/) |
| Isolated component previews and documentation | [Storybook for React/Vite](https://storybook.js.org/docs/get-started/frameworks/react-vite), Docs addon |
| Automated accessibility inspection | Storybook accessibility addon, axe/Playwright |
| Browser interaction checks | [Playwright](https://playwright.dev/docs/accessibility-testing), Chromium |

Existing Lucide icons, React Hook Form, Zod, i18next and TanStack Query remain
available. Components are adopted individually. The new reusable `Button` and
`cn` helper are under `frontend/src/shared/ui/`. Toolkit examples demonstrate
buttons, a focus-trapped dialog, Arabic/RTL, existing controls, a chart with
an HTML data table, and reduced motion. Chart values are synthetic component
examples. Stories have no academic API writes.

## Run previews and checks

Use Node 24. On this Mac, prepend `/usr/local/bin` to PATH when invoking npm
to select the working Node installation:

```sh
cd frontend
export PATH="/usr/local/bin:$PATH"
npm ci
npm run setup:ui           # downloads Playwright Chromium; needed once per version
npm run storybook          # http://localhost:6006
npm run build:storybook    # creates ignored storybook-static/
npm run test:ui            # starts Storybook automatically if needed
npm run test:ui:report
npm test
npm run build
```

Storybook binds to loopback, does not open a browser automatically, and has
telemetry disabled. Its language toolbar switches English and Arabic. The
Arabic dialog story also explicitly sets its dialog's language and direction.
Playwright checks the components using axe, keyboard activation, focus trapping,
Escape dismissal and focus restoration. These checks concern the component
examples, not every application route.

The scoped `glob` override in `package.json` keeps Storybook's docgen dependency
on a patched version without downgrading Storybook. Revisit it when upstream
updates its dependency range.

## Design services

Figma was confirmed installed and enabled. Product Design, MagicPath and Canva
were discovered as additional design services and offered for installation or
connection. They are not confirmed connected. Each needs its own completed
installation/account flow before its service tools can be used. Other plugins
may exist in the [plugin directory](https://chatgpt.com/plugins); this setup is
an inventory of the relevant tools found, not every UI library or service on the internet.

## Verification

- All 34 installed skill entrypoints passed the Codex skill validator.
- The application and Storybook production builds passed.
- All 220 existing frontend tests passed.
- Six Chromium component checks passed, including English/Arabic dialog focus
  behavior and axe checks for buttons, existing controls, charts and motion.
- `npm audit` reported zero vulnerabilities after dependency updates and the
  scoped override.
