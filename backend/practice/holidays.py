"""Statutory public holidays of the German federal states, calculated without a dependency.

Only holidays of a whole state are listed. Holidays of single municipalities (Augsburg, Mariä
Himmelfahrt in Bavaria, Fronleichnam in parts of Saxony and Thuringia) are entered as closures.
A change of the law needs a change of ``_REGIONAL`` or ``_ONCE``.
"""

from datetime import date, timedelta

from django.db import models
from django.utils.translation import gettext_lazy as _


class FederalState(models.TextChoices):
    BADEN_WUERTTEMBERG = "BW", "Baden-Württemberg"
    BAYERN = "BY", "Bayern"
    BERLIN = "BE", "Berlin"
    BRANDENBURG = "BB", "Brandenburg"
    BREMEN = "HB", "Bremen"
    HAMBURG = "HH", "Hamburg"
    HESSEN = "HE", "Hessen"
    MECKLENBURG_VORPOMMERN = "MV", "Mecklenburg-Vorpommern"
    NIEDERSACHSEN = "NI", "Niedersachsen"
    NORDRHEIN_WESTFALEN = "NW", "Nordrhein-Westfalen"
    RHEINLAND_PFALZ = "RP", "Rheinland-Pfalz"
    SAARLAND = "SL", "Saarland"
    SACHSEN = "SN", "Sachsen"
    SACHSEN_ANHALT = "ST", "Sachsen-Anhalt"
    SCHLESWIG_HOLSTEIN = "SH", "Schleswig-Holstein"
    THUERINGEN = "TH", "Thüringen"


# States in which a holiday applies; a holiday that is not listed here applies everywhere.
_REGIONAL = {
    "epiphany": {"BW", "BY", "ST"},
    "womens_day": {"BE", "MV"},
    "easter_sunday": {"BB"},
    "whit_sunday": {"BB"},
    "corpus_christi": {"BW", "BY", "HE", "NW", "RP", "SL"},
    "assumption": {"SL"},
    "childrens_day": {"TH"},
    "reformation": {"BB", "HB", "HH", "MV", "NI", "SN", "ST", "SH", "TH"},
    "all_saints": {"BW", "BY", "NW", "RP", "SL"},
    "repentance": {"SN"},
}
# Holidays a state has declared for a single year.
_ONCE = {("BE", date(2028, 6, 17)): _("75th anniversary of the 1953 uprising")}


def easter_sunday(year: int) -> date:
    """Gregorian Easter (anonymous algorithm of Meeus/Jones/Butcher)."""
    a, (b, c) = year % 19, divmod(year, 100)
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def holidays(year: int, state: str) -> dict[date, str]:
    """Holidays of ``state`` in ``year`` with their (lazily translated) names; empty without a state."""
    if not state:
        return {}
    easter = easter_sunday(year)
    before_advent = date(year, 11, 22)  # Buß- und Bettag: the last Wednesday before 23 November
    days = [
        ("new_year", date(year, 1, 1), _("New Year's Day")),
        ("epiphany", date(year, 1, 6), _("Epiphany")),
        ("womens_day", date(year, 3, 8), _("International Women's Day")),
        ("good_friday", easter - timedelta(days=2), _("Good Friday")),
        ("easter_sunday", easter, _("Easter Sunday")),
        ("easter_monday", easter + timedelta(days=1), _("Easter Monday")),
        ("labour_day", date(year, 5, 1), _("Labour Day")),
        ("ascension", easter + timedelta(days=39), _("Ascension Day")),
        ("whit_sunday", easter + timedelta(days=49), _("Whit Sunday")),
        ("whit_monday", easter + timedelta(days=50), _("Whit Monday")),
        ("corpus_christi", easter + timedelta(days=60), _("Corpus Christi")),
        ("assumption", date(year, 8, 15), _("Assumption Day")),
        ("childrens_day", date(year, 9, 20), _("World Children's Day")),
        ("unity", date(year, 10, 3), _("Day of German Unity")),
        ("reformation", date(year, 10, 31), _("Reformation Day")),
        ("all_saints", date(year, 11, 1), _("All Saints' Day")),
        ("repentance", before_advent - timedelta(days=(before_advent.weekday() - 2) % 7), _("Day of Repentance")),
        ("christmas", date(year, 12, 25), _("Christmas Day")),
        ("boxing_day", date(year, 12, 26), _("Second day of Christmas")),
    ]
    result = {day: name for key, day, name in days if key not in _REGIONAL or state in _REGIONAL[key]}
    result.update({day: name for (where, day), name in _ONCE.items() if where == state and day.year == year})
    return result


def holidays_between(first: date, last: date, state: str) -> dict[date, str]:
    return {
        day: name
        for year in range(first.year, last.year + 1)
        for day, name in holidays(year, state).items()
        if first <= day <= last
    }
