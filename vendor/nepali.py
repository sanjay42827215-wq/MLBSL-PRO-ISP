"""
Nepali (Bikram Sambat) date helpers.

* ``to_bs`` / ``from_bs``      - AD <-> BS conversion
* ``bs_format``                - "2083-06-28 Ashwin (आश्विन)" for display
* ``fiscal_year_of``           - Nepali fiscal year  "2083/84"
* ``quarter_of``               - Q1..Q4 of the Nepali fiscal year
"""
import datetime

from bikram_sambat.conversion import ad_to_bs, bs_to_ad

BS_MONTHS_EN = [
    "Baisakh", "Jestha", "Ashar", "Shrawan", "Bhadra", "Ashwin",
    "Kartik", "Mangsir", "Poush", "Magh", "Falgun", "Chaitra",
]
BS_MONTHS_NE = [
    "बैशाख", "जेठ", "असार", "श्रावण", "भदौ", "आश्विन",
    "कार्तिक", "मंसिर", "पुष", "माघ", "फागुन", "चैत",
]
BS_MONTH_DAYS_EN = [
    31, 31, 32, 31, 31, 31, 30, 29, 30, 29, 30, 30,
]
BS_WEEKDAYS_EN = ["Aitbaar", "Sombar", "Mangalbar", "Budhabar", "Bihibar", "Shukrabar", "Shaniwar"]


def to_bs(ad_date):
    """Return ``(bs_year, bs_month, bs_day)`` for a Gregorian ``date``."""
    if not ad_date:
        return None
    if isinstance(ad_date, datetime.datetime):
        ad_date = ad_date.date()
    y, m, d = ad_to_bs(ad_date)
    return y, m, d


def from_bs(bs_year, bs_month, bs_day):
    """Return the Gregorian ``date`` for a Bikram Sambat date."""
    return bs_to_ad(int(bs_year), int(bs_month), int(bs_day))


def bs_format(ad_date, nepali_month=False):
    """Human readable BS date, e.g. ``2083-06-28 Ashwin``."""
    if not ad_date:
        return "-"
    y, m, d = to_bs(ad_date)
    name = BS_MONTHS_NE[m - 1] if nepali_month else BS_MONTHS_EN[m - 1]
    return f"{y:04d}-{m:02d}-{d:02d} {name}"


def bs_short(ad_date):
    if not ad_date:
        return "-"
    y, m, d = to_bs(ad_date)
    return f"{y}/{m}/{d}"


def fiscal_year_of(ad_date):
    """Nepali fiscal year label, e.g. ``2083/84``.

    The Nepali FY runs Baisakh 1 -> Chaitra end inside the *same* BS year,
    so Baisakh 2083 .. Chaitra 2083 is fiscal year 2083/84.
    """
    if not ad_date:
        return ""
    y, _, _ = to_bs(ad_date)
    return f"{y}/{str(y + 1)[-2:]}"


def quarter_of(ad_date):
    """Fiscal quarter: Q1 Baisakh-Ashar, Q2 Shrawan-Ashwin, Q3 Kartik-Poush, Q4 Magh-Chaitra."""
    if not ad_date:
        return "Q1"
    _, m, _ = to_bs(ad_date)
    if m <= 3:
        return "Q1"
    if m <= 6:
        return "Q2"
    if m <= 9:
        return "Q3"
    return "Q4"


def current_fiscal_year():
    return fiscal_year_of(datetime.date.today())


def bs_today():
    return to_bs(datetime.date.today())
