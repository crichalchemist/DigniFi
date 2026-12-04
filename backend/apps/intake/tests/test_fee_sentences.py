"""Every sentence the server holds about the filing fee reads plainly and gives no advice (4h).

Business intent: whether the fee page shows a sentence beside a payment or Form 103A's or 103B's
card shows it, the filer reads the owner's approved words, at grade 9 or below, and H6's three
business-day sentences at grade 8 or below with any holiday's name in them. None tells the filer
what to pay or what the court will do. Each carries counsel mark C-38 in the source, so counsel
finds it.
A text of fewer than five words is unscored, the tests' rule.
"""

import re
from datetime import datetime

from django.conf import settings

from apps.content.management.commands.check_reading_level import flesch_kincaid_grade
from apps.districts import fee_schedule
from apps.forms import registry
from apps.intake import installments, serializers
from apps.intake.business_days import holidays, why_not_business_day

# Copied by value from apps/districts/tests/test_exemption_catalog.py (never imported, so a
# change there can't loosen this one), with the means test's two refused words added.
ADVICE = [
    r"\bshould\b",
    r"\brecommend",
    r"\bwe suggest\b",
    r"\byou must\b",
    r"\badvise",
    r"\bwill be discharged\b",
    r"\byou will keep\b",
    r"\byou qualify\b",
    r"\byou will qualify\b",
    r"\byou will probably\b",
    r"\byou are eligible\b",
    r"\bthis is the best option\b",
    r"\byou need to file\b",
    r"\bpaid first\b",
    r"\bis (a )?priority\b",
    r"\bpriority claim",
    r"\bprotect",
    r"\bcovered\b",
    r"\byou keep\b",
    r"\bbest set\b",
    r"\bqualif",
    r"\beligible\b",
    r"\bovercome\b",
    r"\brebut",
]

# The schedule's sentences the page shows too (OC §2.3), and the three it never sends (OC §2.4).
SHARED = (
    "FEE_ROW_AMOUNT_MISSING",
    "FEE_ROW_AMOUNT_SHAPE",
    "FEE_ROW_AMOUNT_ZERO",
    "FEE_ROW_WHEN_MISSING",
    "FEE_ROW_DATE_MISSING",
    "FEE_ROW_DATE_SHAPE",
    "FEE_ROW_DATE_PAST",
    "FEE_ROW_DATE_LATE",
    "FEE_BUSINESS_DAY_WEEKEND",
    "FEE_BUSINESS_DAY_HOLIDAY",
    "FEE_BUSINESS_DAY_OBSERVED",
    "FEE_TOTAL_NOT_FEE",
)
SERVER_ONLY = ("FEE_ROW_WITH_PETITION_NOT_FIRST", "FEE_TOO_MANY", "FORM_103A_NO_SCHEDULE")
# Form 103B lines 17-19's refusals, which 103B's requires raises in registry.py (OC §2.5, H4).
WAIVER_GAPS = (
    "WAIVER_GAP_L17",
    "WAIVER_GAP_L17_WHOM",
    "WAIVER_GAP_L17_OTHER",
    "WAIVER_GAP_L17_AMOUNT",
    "WAIVER_GAP_L18",
    "WAIVER_GAP_L18_WHOM",
    "WAIVER_GAP_L18_OTHER",
    "WAIVER_GAP_L18_AMOUNT",
    "WAIVER_GAP_L19",
    "WAIVER_GAP_L19_WHO_WAS_PAID",
    "WAIVER_GAP_L19_WAS_PAID_OTHER",
    "WAIVER_GAP_L19_WHO_PAID",
    "WAIVER_GAP_L19_PAID_BY_OTHER",
    "WAIVER_GAP_L19_AMOUNT",
)

# OC §2.4's cells, copied through the Read tool and checked against them (R-24).
APPROVED_SERVER = {
    "FEE_ROW_WITH_PETITION_NOT_FIRST": (
        "Form 103A offers With the filing of the petition for payment 1 only."
    ),
    "FEE_TOO_MANY": "Form 103A takes up to four payments.",
    "FORM_103A_NO_SCHEDULE": "Type the payments you propose for Form 103A.",
    # OC §2.5's cells, copied through the Read tool and checked against them (R-24, R2-3).
    "WAIVER_GAP_L17": "Answer whether you have paid anyone for services for this case.",
    "WAIVER_GAP_L17_WHOM": "Say whom you paid for services for this case.",
    "WAIVER_GAP_L17_OTHER": "You checked Someone else as a person you paid. Say who it is.",
    "WAIVER_GAP_L17_AMOUNT": "Say how much you paid for services for this case.",
    "WAIVER_GAP_L18": (
        "Answer whether you have promised to pay, or expect to pay, someone for services for your "
        "case."
    ),
    "WAIVER_GAP_L18_WHOM": "Say whom you expect to pay for services for your case.",
    "WAIVER_GAP_L18_OTHER": (
        "You checked Someone else as a person you expect to pay. Say who it is."
    ),
    "WAIVER_GAP_L18_AMOUNT": "Say how much you expect to pay for services for your case.",
    "WAIVER_GAP_L19": (
        "Answer whether anyone has paid someone on your behalf for services for this case."
    ),
    "WAIVER_GAP_L19_WHO_WAS_PAID": "Say who was paid on your behalf.",
    "WAIVER_GAP_L19_WAS_PAID_OTHER": (
        "You checked Someone else as a person paid on your behalf. Say who it is."
    ),
    "WAIVER_GAP_L19_WHO_PAID": "Say who paid on your behalf.",
    "WAIVER_GAP_L19_PAID_BY_OTHER": (
        "You checked Someone else as the one who paid on your behalf. Say who it is."
    ),
    "WAIVER_GAP_L19_AMOUNT": "Say how much someone else paid on your behalf.",
}

HOLIDAY_NAMES = sorted(set(holidays(2027).values()))
# Each placeholder group and every way it is filled (OC §2.3's grades, H6's names).
FILLS = [
    ({"n"}, [{"n": "4"}]),
    (
        {"total", "fee"},
        [
            {"total": "$253", "fee": "$338"},
            {"total": "$253.50", "fee": "$338.00"},
            {"total": "$1,253", "fee": "$1,338"},
        ],
    ),
    ({"date"}, [{"date": "12/05/2026"}]),
    ({"weekday"}, [{"weekday": "Saturday"}, {"weekday": "Sunday"}]),
    ({"holiday"}, [{"holiday": name} for name in HOLIDAY_NAMES]),
]

# OC §2.6's own fill dates for H6's shapes; each date's name comes from the business-day rule.
H6_FILLS = [
    ("FEE_BUSINESS_DAY_WEEKEND", "12/05/2026"),
    ("FEE_BUSINESS_DAY_WEEKEND", "12/06/2026"),
    *[
        ("FEE_BUSINESS_DAY_HOLIDAY", typed)
        for typed in (
            "01/01/2027",
            "01/18/2027",
            "02/15/2027",
            "05/31/2027",
            "06/19/2026",
            "07/04/2028",
            "09/06/2027",
            "10/11/2027",
            "11/11/2026",
            "11/25/2027",
            "12/25/2026",
        )
    ],
    *[
        ("FEE_BUSINESS_DAY_OBSERVED", typed)
        for typed in ("12/31/2027", "06/18/2027", "07/05/2027", "11/10/2028", "12/24/2027")
    ],
]
KIND_OF_SHAPE = {
    "FEE_BUSINESS_DAY_WEEKEND": "weekend",
    "FEE_BUSINESS_DAY_HOLIDAY": "holiday",
    "FEE_BUSINESS_DAY_OBSERVED": "observed",
}
# The only names the "day off for" shape can carry: the days that can move (OC §1.5).
MOVABLE = {
    "New Year's Day",
    "Juneteenth National Independence Day",
    "Independence Day",
    "Veterans Day",
    "Christmas Day",
}


def _sentences() -> dict[str, str]:
    found = {name: getattr(installments, name) for name in (*SHARED, *SERVER_ONLY)}
    found["NO_FILING_FEE"] = fee_schedule.NO_FILING_FEE
    found["FEE_AMOUNT_SHAPE"] = serializers.FEE_AMOUNT_SHAPE
    found.update({name: getattr(registry, name) for name in WAIVER_GAPS})
    return found


def _filled(text: str, values: dict[str, str]) -> str:
    """As the filer reads it: a name that ends in a period takes the sentence's own (4h-5)."""
    filled = text.format(**values)
    return filled[:-1] if filled.endswith("..") else filled


def _variants(text: str) -> list[str]:
    found = set(re.findall(r"\{(\w+)\}", text))
    assert found <= {key for keys, _ in FILLS for key in keys}, text
    fills: list[dict[str, str]] = [{}]
    for keys, options in FILLS:
        if keys & found:
            fills = [{**fill, **option} for fill in fills for option in options]
    return [_filled(text, fill) for fill in fills]


def _scored(text: str) -> bool:
    return len(re.findall(r"[a-zA-Z]+", text)) >= 5


def _h6_sentence(name: str, typed: str) -> tuple[str, str]:
    """The shape filled for a typed date, and the name the business-day rule gives it."""
    kind, day_name = why_not_business_day(datetime.strptime(typed, "%m/%d/%Y").date())
    assert kind == KIND_OF_SHAPE[name], (name, typed)  # a mistyped date fails here, loudly
    key = "weekday" if kind == "weekend" else "holiday"
    return _filled(getattr(installments, name), {"date": typed, key: day_name}), day_name


def test_each_fee_sentence_reads_at_grade_9_or_below():
    for name, text in _sentences().items():
        for filled in _variants(text):
            if _scored(filled):
                assert flesch_kincaid_grade(filled)[0] <= 9.0, (name, filled)


def test_the_business_day_shapes_read_at_grade_8_or_below_with_every_holiday():
    grades = {}
    named = {"FEE_BUSINESS_DAY_HOLIDAY": set(), "FEE_BUSINESS_DAY_OBSERVED": set()}
    for name, typed in H6_FILLS:
        text, day_name = _h6_sentence(name, typed)
        if name in named:
            named[name].add(day_name)
        grades[(name, typed)] = flesch_kincaid_grade(text)[0]
        assert grades[(name, typed)] <= 8.0, text
    assert named["FEE_BUSINESS_DAY_HOLIDAY"] == set(HOLIDAY_NAMES)
    assert named["FEE_BUSINESS_DAY_OBSERVED"] == MOVABLE
    # OC §2.6's pinned worst case: Juneteenth on its own day, the longest name in the longest
    # shape. No word may be added to H6's shapes.
    assert max(grades, key=grades.get) == ("FEE_BUSINESS_DAY_HOLIDAY", "06/19/2026")


def test_no_fee_sentence_gives_advice():
    for name, text in _sentences().items():
        for candidate in (text, *_variants(text)):
            for pattern in ADVICE:
                assert not re.search(pattern, candidate, re.I), (name, pattern)


def test_each_server_only_sentence_is_the_owners_approved_words():
    assert set(APPROVED_SERVER) == {*SERVER_ONLY, *WAIVER_GAPS}
    for name, words in APPROVED_SERVER.items():
        source = registry if name in WAIVER_GAPS else installments
        assert getattr(source, name) == words, name


def test_every_server_fee_sentence_carries_the_c38_mark():
    marked = {
        "apps/intake/installments.py": (*SHARED, *SERVER_ONLY),
        "apps/districts/fee_schedule.py": ("NO_FILING_FEE",),
        "apps/intake/serializers.py": ("FEE_AMOUNT_SHAPE",),
        "apps/forms/registry.py": WAIVER_GAPS,
    }
    for path, names in marked.items():
        lines = (settings.BASE_DIR / path).read_text().splitlines()
        for name in names:
            at = [i for i, line in enumerate(lines) if line.startswith(f"{name} =")]
            assert len(at) == 1, (path, name)
            assert at[0] > 0 and lines[at[0] - 1] == "# DRAFT: counsel C-38", (path, name)
