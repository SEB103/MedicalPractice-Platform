"""Interface texts: catalog files -> database -> website and e-mails.

The catalog files ``i18n/catalog/en.json`` (source) and ``de.json`` (translation) are data, not
code: flat objects ``{"public.home.hero.title": "..."}``. ``sync`` copies them into the ``Text``
table without touching texts the practice has edited. Lookups fall back from the requested
language to English and, as a last resort, to the key itself (a test keeps keys complete).
"""

import json
import re
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Max

from .models import Text

PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
_cache: dict[tuple[str, str], dict[str, str]] = {}


def languages() -> list[str]:
    return [code for code, _ in settings.LANGUAGES]


def load_catalog(language: str, directory: Path | None = None) -> dict[str, str]:
    path = Path(directory or settings.TEXT_CATALOG_DIR) / f"{language}.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(key): str(value) for key, value in data.items()}


def placeholders(text: str) -> set[str]:
    return set(PLACEHOLDER.findall(text))


@transaction.atomic
def sync(directory: Path | None = None) -> dict:
    """Add new keys, refresh unedited texts; report keys that left the catalog (never deletes)."""
    added = updated = 0
    obsolete: set[str] = set()
    for language in languages():
        catalog = load_catalog(language, directory)
        existing = {t.key: t for t in Text.objects.filter(language=language)}
        new = [
            Text(key=k, language=language, value=v, section=k.split(".", 1)[0])
            for k, v in catalog.items()
            if k not in existing
        ]
        Text.objects.bulk_create(new)
        added += len(new)
        for key, text in existing.items():
            if key in catalog and not text.edited_by_practice and text.value != catalog[key]:
                text.value = catalog[key]
                text.save(update_fields=["value", "updated_at", "section"])
                updated += 1
            elif key not in catalog:
                obsolete.add(key)
    _cache.clear()
    return {"added": added, "updated": updated, "obsolete": sorted(obsolete)}


def sync_after_migrate(using="default", **kwargs) -> None:
    """Keep the database in step with the catalog on every ``migrate`` (deployments, tests)."""
    from django.db import connections

    if Text._meta.db_table in connections[using].introspection.table_names():
        sync()


def version() -> str:
    stats = Text.objects.aggregate(changed=Max("updated_at"), count=Count("pk"))
    changed = stats["changed"].strftime("%Y%m%d%H%M%S%f") if stats["changed"] else "0"
    return f"{changed}-{stats['count']}"


def texts_for(language: str) -> tuple[str, dict[str, str]]:
    """(version, {key: text}) for ``language`` with English filling the gaps."""
    current = version()
    cached = _cache.get((language, current))
    if cached is None:
        merged = dict(Text.objects.filter(language=settings.SOURCE_LANGUAGE).values_list("key", "value"))
        if language != settings.SOURCE_LANGUAGE:
            merged.update((k, v) for k, v in Text.objects.filter(language=language).values_list("key", "value") if v)
        for stale in [k for k in _cache if k[1] != current]:
            del _cache[stale]
        _cache[(language, current)] = cached = merged
    return current, cached


def t(key: str, language: str | None = None, **params) -> str:
    """Text for ``key`` in ``language`` (default: the active language, see ``config.language``).

    ``{name}`` placeholders are filled only from ``params``.
    """
    from config.language import active_language

    _, texts = texts_for(language or active_language())
    value = texts.get(key, key)
    if not params:
        return value
    return PLACEHOLDER.sub(lambda m: str(params[m.group(1)]) if m.group(1) in params else m.group(0), value)
