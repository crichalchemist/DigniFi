"""The business-day rule Form 103A's dates are checked against.

A business day is a weekday that is neither one of the eleven days 5 U.S.C. 6103(a)
names nor the day the federal government observes one of them on (the Friday before
a Saturday holiday, the Monday after a Sunday holiday). Inauguration Day and a
court's own closings are not refused. Standard library only; the browser's copy is
frontend/src/pages/filingFee/businessDays.ts, and one case file holds both to the
same answers.
"""

from datetime import date, timedelta

MONDAY, THURSDAY = 0, 3


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    last = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def holidays(year: int) -> dict[date, str]:
    """The eleven 6103(a) days of `year`, each with its name."""
    return {
        date(year, 1, 1): "New Year's Day",
        _nth_weekday(year, 1, MONDAY, 3): "the Birthday of Martin Luther King, Jr.",
        _nth_weekday(year, 2, MONDAY, 3): "Washington's Birthday",
        _last_weekday(year, 5, MONDAY): "Memorial Day",
        date(year, 6, 19): "Juneteenth National Independence Day",
        date(year, 7, 4): "Independence Day",
        _nth_weekday(year, 9, MONDAY, 1): "Labor Day",
        _nth_weekday(year, 10, MONDAY, 2): "Columbus Day",
        date(year, 11, 11): "Veterans Day",
        _nth_weekday(year, 11, THURSDAY, 4): "Thanksgiving Day",
        date(year, 12, 25): "Christmas Day",
    }


def why_not_business_day(day: date) -> tuple[str, str] | None:
    """Why `day` is not a business day: (kind, name), or None when it is one."""
    if day.weekday() == 5:
        return ("weekend", "Saturday")
    if day.weekday() == 6:
        return ("weekend", "Sunday")
    own = holidays(day.year)
    if day in own:
        return ("holiday", own[day])
    # Read a year ahead: January 1 on a Saturday is observed on December 31.
    for year in (day.year, day.year + 1):
        for holiday, name in holidays(year).items():
            if holiday.weekday() == 5 and day == holiday - timedelta(days=1):
                return ("observed", name)
            if holiday.weekday() == 6 and day == holiday + timedelta(days=1):
                return ("observed", name)
    return None


def next_business_day(day: date) -> date:
    """`day` when it is a business day, else the first later one."""
    while why_not_business_day(day) is not None:
        day += timedelta(days=1)
    return day
