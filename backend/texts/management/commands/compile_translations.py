"""Compile ``locale/<lang>/LC_MESSAGES/django.po`` into ``django.mo`` without GNU gettext.

Admin labels are written in English and translated in ``backend/locale/de/LC_MESSAGES/django.po``
(ADR 0006). ``manage.py compilemessages`` does the same where GNU gettext is installed; this command
also works on Windows. A test fails when a ``.mo`` file no longer matches its ``.po`` file.
"""

import ast
import struct
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


def read_po(path: Path) -> dict[str, str]:
    """``{msgid: msgstr}`` of a simple .po file (no plural forms, no contexts); includes the header."""
    messages: dict[str, str] = {}
    msgid = msgstr = None
    target = None

    def flush():
        if msgid is not None and msgstr is not None:
            messages[msgid] = msgstr

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("msgid "):
            flush()
            msgid, msgstr, target = ast.literal_eval(line[6:]), None, "id"
        elif line.startswith("msgstr "):
            msgstr, target = ast.literal_eval(line[7:]), "str"
        elif line.startswith('"'):
            piece = ast.literal_eval(line)
            if target == "id":
                msgid += piece
            else:
                msgstr += piece
        else:
            raise ValueError(f"{path}: unsupported line: {raw}")
    flush()
    return messages


def write_mo(messages: dict[str, str], path: Path) -> None:
    """Write a GNU .mo file (format as in CPython's Tools/i18n/msgfmt.py); untranslated entries are skipped."""
    entries = sorted((k.encode(), v.encode()) for k, v in messages.items() if v or not k)
    ids = strs = b""
    offsets = []
    for key, value in entries:
        offsets.append((len(ids), len(key), len(strs), len(value)))
        ids += key + b"\0"
        strs += value + b"\0"
    key_start = 7 * 4 + 16 * len(entries)
    value_start = key_start + len(ids)
    table = []
    for id_offset, id_length, _str_offset, _str_length in offsets:
        table += [id_length, id_offset + key_start]
    for _id_offset, _id_length, str_offset, str_length in offsets:
        table += [str_length, str_offset + value_start]
    header = struct.pack("<7I", 0x950412DE, 0, len(entries), 7 * 4, 7 * 4 + len(entries) * 8, 0, 0)
    path.write_bytes(header + struct.pack(f"<{len(table)}I", *table) + ids + strs)


def po_files():
    for locale_dir in settings.LOCALE_PATHS:
        yield from sorted(Path(locale_dir).glob("*/LC_MESSAGES/django.po"))


class Command(BaseCommand):
    help = "Compile the admin translations (.po -> .mo) without GNU gettext."

    def handle(self, *args, **options):
        for po in po_files():
            write_mo(read_po(po), po.with_suffix(".mo"))
            self.stdout.write(f"{po.with_suffix('.mo')}")
