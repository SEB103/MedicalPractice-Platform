"""A fictional, blank sample "Anamnesebogen" as PDF, built without extra dependencies.

Used for demos and tests: the practice replaces it with its own form in "Erstbesuch". The file
contains no personal data; patients print it, fill it in by hand and bring it along.
"""

from dataclasses import dataclass, field

A4 = (595, 842)
LEFT, RIGHT, TOP, BOTTOM = 50, 545, 792, 60
FIRST_PAGE_QUESTIONS = 6

PERSONAL = [
    "Name, Vorname",
    "Geburtsdatum",
    "Anschrift",
    "Telefon",
    "Krankenkasse bzw. Versicherung",
    "Hausärztin / Hausarzt",
]
WHICH = "Wenn ja, welche:"
QUESTIONS = [
    ("Haben Sie Allergien oder Unverträglichkeiten (z. B. Medikamente, Pflaster, Latex, Nahrungsmittel)?", WHICH),
    ("Nehmen Sie regelmäßig Medikamente ein (auch Nahrungsergänzung)? Bitte Medikamentenplan mitbringen.", WHICH),
    ("Nehmen Sie blutverdünnende Medikamente ein?", WHICH),
    (
        "Haben Sie chronische Erkrankungen (z. B. Bluthochdruck, Diabetes, Asthma, Herz- oder "
        "Schilddrüsenerkrankung)?",
        WHICH,
    ),
    ("Wurden Sie schon einmal operiert oder im Krankenhaus behandelt?", "Wenn ja, was und wann:"),
    ("Gibt es Erkrankungen in Ihrer Familie (z. B. Herzinfarkt, Schlaganfall, Krebs, Diabetes)?", WHICH),
    ("Rauchen Sie oder haben Sie früher geraucht?", "Wenn ja, wie viel und seit wann:"),
    ("Trinken Sie regelmäßig Alkohol?", "Wenn ja, wie viel:"),
    ("Sind Sie schwanger oder könnte eine Schwangerschaft bestehen?", "Wenn ja, Schwangerschaftswoche:"),
    ("Ist Ihr Impfschutz aktuell (z. B. Tetanus, Masern)? Bitte Impfpass mitbringen.", "Letzte Impfungen:"),
]


def _pdf_text(text: str) -> str:
    raw = text.encode("cp1252").decode("latin-1")
    return raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap(text: str, size: float, width: float) -> list[str]:
    limit = int(width / (size * 0.5))  # Helvetica averages about half the font size per glyph.
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > limit:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


@dataclass
class _Page:
    ops: list[str] = field(default_factory=list)
    y: float = TOP

    def text(self, text: str, size: float = 10, bold: bool = False, x: float = LEFT, width: float = RIGHT - LEFT):
        for line in _wrap(text, size, width):
            self.ops.append(f"BT /{'F2' if bold else 'F1'} {size} Tf {x} {self.y:.1f} Td ({_pdf_text(line)}) Tj ET")
            self.y -= size * 1.35

    def line(self, x1: float, x2: float, y: float | None = None):
        y = self.y if y is None else y
        self.ops.append(f"0.6 w {x1} {y:.1f} m {x2} {y:.1f} l S")

    def box(self, x: float, y: float):
        self.ops.append(f"0.8 w {x} {y:.1f} 9 9 re S")

    def gap(self, points: float):
        self.y -= points


def _personal(page: _Page):
    page.text("Persönliche Angaben", 12, bold=True)
    page.gap(6)
    for label in PERSONAL:
        page.text(label, 9)
        page.gap(10)
        page.line(LEFT, RIGHT)
        page.gap(10)
    page.text("Versicherung:", 9)
    page.y += 12.15
    for i, label in enumerate(("gesetzlich", "privat", "Selbstzahler")):
        x = LEFT + 80 + i * 110
        page.box(x, page.y - 1)
        page.text(label, 9, x=x + 14, width=90)
        page.y += 12.15
    page.gap(24)


def _question(page: _Page, number: int, question: str, detail: str):
    page.text(f"{number}. {question}", 10, width=RIGHT - LEFT - 110)
    page.y += 13.5
    for i, label in enumerate(("ja", "nein")):
        x = RIGHT - 95 + i * 50
        page.box(x, page.y - 1)
        page.text(label, 9, x=x + 13, width=40)
        page.y += 12.15
    page.y -= 13.5 + 4
    page.text(detail, 8)
    page.gap(8)
    page.line(LEFT + 130, RIGHT, page.y + 12)
    page.gap(6)


def _footer(page: _Page, number: int, total: int):
    page.y = BOTTOM - 25
    page.text(f"Muster · Praxis Linden (fiktiv) · keine echten Daten · Seite {number} von {total}", 8)


def anamnesis_form_pages() -> list[list[str]]:
    first = _Page()
    first.text("Anamnesebogen", 20, bold=True)
    first.text("Praxis Linden · Muster für die Demonstration – keine echten Daten", 9)
    first.gap(8)
    first.text(
        "Bitte füllen Sie diesen Bogen vor Ihrem ersten Termin aus und bringen Sie ihn unterschrieben "
        "mit. Ihre Angaben unterliegen der ärztlichen Schweigepflicht. Bitte senden Sie den ausgefüllten "
        "Bogen nicht per E-Mail.",
        10,
    )
    first.gap(12)
    _personal(first)
    first.text("Gesundheitsfragen", 12, bold=True)
    first.gap(6)
    for number, (question, detail) in enumerate(QUESTIONS[:FIRST_PAGE_QUESTIONS], start=1):
        _question(first, number, question, detail)

    second = _Page()
    second.text("Gesundheitsfragen (Fortsetzung)", 12, bold=True)
    second.gap(6)
    rest = QUESTIONS[FIRST_PAGE_QUESTIONS:]
    for number, (question, detail) in enumerate(rest, start=FIRST_PAGE_QUESTIONS + 1):
        _question(second, number, question, detail)
    second.text(f"{len(QUESTIONS) + 1}. Grund Ihres Besuchs und aktuelle Beschwerden:", 10)
    for _ in range(3):
        second.gap(16)
        second.line(LEFT, RIGHT)
    second.gap(28)
    second.text("Befundübermittlung (freiwillig)", 12, bold=True)
    second.gap(4)
    second.box(LEFT, second.y - 1)
    second.text(
        "Ich bin einverstanden, dass Befunde an meine Hausärztin / meinen Hausarzt übermittelt werden. "
        "Diese Einwilligung kann ich jederzeit für die Zukunft widerrufen.",
        9,
        x=LEFT + 16,
        width=RIGHT - LEFT - 16,
    )
    second.gap(40)
    second.line(LEFT, LEFT + 200)
    second.line(LEFT + 260, RIGHT)
    second.gap(12)
    second.text("Ort, Datum", 8)
    second.y += 10.8
    second.text("Unterschrift der Patientin / des Patienten (bzw. gesetzliche Vertretung)", 8, x=LEFT + 260, width=240)

    pages = [first, second]
    for number, page in enumerate(pages, start=1):
        _footer(page, number, len(pages))
    return [page.ops for page in pages]


def anamnesis_form_pdf() -> bytes:
    """Two A4 pages, Helvetica with WinAnsi encoding (German umlauts), valid cross-reference table."""
    pages = anamnesis_form_pages()
    objects: list[bytes] = []
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(pages)))
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    for name in ("Helvetica", "Helvetica-Bold"):
        objects.append(f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} /Encoding /WinAnsiEncoding >>".encode())
    for i, ops in enumerate(pages):
        stream = "\n".join(ops).encode("latin-1")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4[0]} {A4[1]}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>".encode()
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
    info = len(objects) + 1
    objects.append(b"<< /Title (Anamnesebogen - Muster) /Producer (MedicalPractice) >>")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{offset:010d} 00000 n \n" for offset in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
