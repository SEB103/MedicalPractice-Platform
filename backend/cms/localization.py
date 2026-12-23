"""Practice content in German and English (ADR 0006, stage E5).

Each translatable CMS field ``x`` has an English twin ``x_en``. German is the practice's main
language and binding for legal pages; English is optional. A visitor gets the field in their
language and, when it is empty, the other one.
"""

from config.language import active_language


def filled(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    try:
        return len(value) > 0
    except TypeError:
        return True


def pick(obj, field: str, language: str | None = None):
    """``obj.<field>`` in ``language`` (default: the active one), else in the other language."""
    language = language or active_language()
    german, english = getattr(obj, field), getattr(obj, f"{field}_en")
    first, second = (english, german) if language == "en" else (german, english)
    return first if filled(first) else second


def page_language(page, language: str | None = None) -> str:
    """Language a whole legal page is shown in: English only when its title and sections are filled.

    Legal texts are never mixed field by field; the German version is binding.
    """
    language = language or active_language()
    if language == "en" and filled(page.title_en) and filled(page.sections_en):
        return "en"
    return "de"
