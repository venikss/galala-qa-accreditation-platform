# Interface languages

The React platform and retained course editor share the same English/Arabic
language state. `frontend/src/i18n/index.ts` loads the saved `galala-language`
preference and updates the document `lang` and `dir` attributes. The switch is
available before sign-in and in both application shells. Locale changes update
copy in place without replacing form state or changing persisted values.

Interface messages live in `frontend/src/i18n/ui.ar.json`; English enum and
field labels live in `ui.en.json`. Components subscribe with `useLocale()` and
render controlled interface text through `uiText()`. The existing keyed
`en.json`/`ar.json` resources continue to serve the course navigation.

Use canonical English messages in transient state and translate when rendering.
For new copy containing values, use named placeholders rather than concatenated
translated fragments. Known legacy validation and server messages are matched
against explicit message templates. API field errors are formatted as readable
messages rather than a JSON object. Requests also include the selected language
in `Accept-Language`.

Use `sourceText(english, arabic)` for accreditation definitions. The supplied
frameworks include 311 Arabic strings in English-tagged title, guidance or
requirement fields. `framework.en.json` supplies English display translations;
the framework originals, imported versions and checksums remain unchanged.
The Arabic source remains authoritative; the academic owner should review the
English presentation wording. Unknown untranslated Arabic-only definitions show
a localized translation-unavailable message in English rather than silently
using the other language.

Do not translate stored narratives, editable names, course catalog text, file
names, codes, hashes or selected option values. Translate option captions while
retaining API enum values. Existing document exports retain their template's
language; changing the interface language does not rewrite an official report.

Run these checks from `frontend/`:

```sh
npm run check:i18n
npm test
npm run build
```

The CI coverage check rejects untranslated JSX copy, missing literal message
translations, missing schema field labels and missing translations in either
bundled framework edition. Regression tests exercise login switching, persisted
startup language, framework guidance, statuses, errors, course options, draft
preservation and unchanged self-study save payloads. Visual browser acceptance
remains in `MANUAL_ACCEPTANCE.md` and is performed by the user.
