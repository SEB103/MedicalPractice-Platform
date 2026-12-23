# ADR 0006: Interface texts in the database, English source, German default

Status: accepted (2026-12-23)

## Context

The website had German interface text written directly into components. The practice wants to
change wording without a developer, and the site needs English next to German. Practice-edited
text may contain characters such as `@`, `|`, `{` or `}` (e-mail addresses, opening hours).

## Options

1. **Own small text module, texts in a Django model, catalog files in the repository** - plain
   `{name}` placeholders only, nothing else is special; the practice edits texts in the admin.
2. vue-i18n with message files - widely used, but its message syntax treats `@`, `|`, `{`, `}` as
   syntax, so a practice edit like an e-mail address can break a text; it also adds a dependency
   for features we do not need.
3. Django gettext for the website too - fits the admin, but `.po` files need a developer and a
   deployment for every wording change.

## Decision

Option 1.

- **Keys, not text, in code.** Components call `$t('area.page.element')` (or `t()` in scripts,
  `$tn()` for plural forms with `.one`/`.other`). ESLint (`@intlify/vue-i18n/no-raw-text`) fails on
  text written into templates.
- **Catalog** `i18n/catalog/en.json` (source) and `de.json` (translation), same keys and placeholders
  (checked by `frontend/tests/i18n.test.ts`). English is the source because it is the stable
  reference for keys and future translations; **German is the default site language**.
- **Database.** The `texts` app stores one row per key and language. `migrate` (and
  `manage.py sync_texts`) adds new keys and updates texts the practice has not edited; edited texts
  are kept and obsolete keys are reported, not deleted. Praxisleitung edits texts in
  "Einstellungen → Texte der Website" (filter by language, section, untranslated, edited); a text
  must keep the placeholders of the English source.
- **API.** `GET /api/v1/texts/?lang=de|en` (public, no personal data) returns all texts of a
  language, English filling gaps, with an ETag and five minutes of caching.
- **Website.** At start the website loads the stored language (localStorage
  `medicalpractice-language`, otherwise German; browser settings are ignored so the practice's
  default holds), falls back to the bundled catalog if the API fails or in the static demo, and
  switches Quasar's own labels and `<html lang>`. Lookup: chosen language, then English, then the key.
  Requests send `X-Language`; known API error codes (`errors.api.<code>`) are shown from the catalog.
- **Patient e-mails, calendar files and API messages** (stage E4) use the same texts on the server
  (`texts.catalog.t`, template tag `{% text "email.<kind>.<part>" %}`; date formats are texts too,
  `email.format.*`). Each account stores `language`: the website language at registration,
  invitation and login, and on every switch while signed in (`PATCH /api/v1/me/`). E-mails and
  calendar files use it; patients without an account get German. API messages follow the request's
  `X-Language` (German without it).
- **Admin labels** (stage E6) use Django's gettext instead of database texts: the admin is for the
  practice team, and its labels change with the code. Code and admin templates contain English
  (`_("...")`, `{% translate %}`); `backend/locale/de/LC_MESSAGES/django.po` holds the German
  translation and the compiled `django.mo` is committed, so neither builds nor servers need GNU
  gettext (`manage.py compile_translations` compiles it; `compilemessages` works too). The admin is
  German; a staff member can choose English in the Wagtail account settings. Tests fail when a label
  has no German translation or the `.mo` file is out of date. Patient documents the admin produces
  (data export) stay German.
- **Practice content in the CMS** (stage E5) is the practice's own text, not interface text: every
  translatable field (`SiteContent`, `PracticeContact`, `FirstVisit`, `FaqItem`, `LegalPage`,
  `practice.Service`) has an English twin `<field>_en` next to it; the existing field stays German.
  The admin shows tabs "Deutsch | Englisch" (plus "Einstellungen" for fields without language).
  `GET /api/v1/content/?lang=` (else `X-Language`) and the services list return each field in the
  visitor's language and, when it is empty, in the other one (`cms.localization.pick`). An FAQ entry
  is shown in English only when question and answer are both translated. A legal page is never mixed:
  English only when its English title and sections are filled (`language: "en"`), and the website then
  says "Übersetzung zur Information; maßgeblich ist die deutsche Fassung"; otherwise English visitors
  see the German page with a note that it exists in German only. Legal templates stay German and the
  placeholder check (`cms.E002`) looks at the German text only, because it is the binding one.
- **Demo data** in `frontend/src/mocks/` (fictional practices, appointment types, home page, FAQ,
  first-visit hint) exists in German and English and switches with the language
  (`mocks/demo-language.ts`); ids, durations and icons are shared. It also is the fallback where the
  CMS is empty. The demo legal drafts are German only.
- **Not covered here:** management command output.

## Consequences

- Every new interface text needs a key in both catalog files; the test and the lint rule catch
  missing keys and raw text.
- Changing a catalog text in the repository reaches the database only for texts the practice has
  not edited; texts the practice edited stay as they are.
- A third language needs an entry in `LANGUAGES`, a catalog file, a Quasar language pack and the
  switch; no code changes in components.
