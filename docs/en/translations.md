# Translations

[Documentation](README.md) · [Deutsch](../de/translations.md)

MedicalPractice has two languages: English is the source, German the translation and the default
for visitors (ADR 0006). There are three kinds of text.

## 1. Interface texts (website, e-mails, help)

- Code contains only keys such as `booking.submit`, never visible text. ESLint rejects text written
  directly into Vue templates.
- The texts live in `i18n/catalog/en.json` (source) and `de.json` (translation): flat objects
  `{"key": "text"}` with the same keys and the same placeholders (`{date}`) in both files.
- `migrate` and `manage.py sync_texts` copy new and changed catalog texts into the database. Texts
  the practice changed in the administration are never overwritten.
- The website loads the texts from `GET /api/v1/texts/?lang=de|en` and falls back to the texts built
  into the bundle when the server is unreachable. E-mails and calendar files use the patient's
  stored language.
- Praxisleitung edits texts under "Texte der Website": search, filter by area and language, "only
  texts without a German translation". Placeholders must stay as in the English source.

Adding or changing a text as a developer: add the key to both catalog files, use it with `t('key')`
in the website or `{% text "key" %}` in templates, run the tests (they check that both catalogs have
the same keys and placeholders and that every key used in code exists).

## 2. Practice content (written in the administration)

Home page, about me, contact notes, first visit, FAQ, appointment types and legal pages have a
"Deutsch" and an "Englisch" tab. English visitors see the English text where it is filled and the
German text where it is empty. Legal pages switch to English only when title and sections are
translated; the German version stays binding.

## 3. Administration labels

Labels, messages and page texts of the administration are English in the code (`gettext`) and
translated in `backend/locale/de/LC_MESSAGES/django.po`. After editing the `.po` file run
`python manage.py compile_translations` (no GNU gettext needed) and commit `django.mo` too. A test
fails when a label has no German translation.

## Adding a third language

Possible, but more than a catalog file:

1. Add the language to `LANGUAGES` in `backend/config/settings.py` and to the website's language
   list and switch (`frontend/src/i18n/`).
2. Create `i18n/catalog/<code>.json` with every key of `en.json`.
3. For the administration: a `backend/locale/<code>/LC_MESSAGES/django.po`.
4. Practice content has fixed German and English fields; another language needs new model fields,
   a migration and an extra tab (see `cms/localization.py` and `cms/panels.py`).
5. Check dates and number formats, the patient e-mails and the legal pages with the practice.
