"""Every counsel mark of 4i-i outside copy.ts and formText.ts, pinned (R-29, I4, I7).

Each source is read as text. A target line is found by a regex anchored on its constant, key or
parameter, and the line directly above it must hold exactly the mark. The sentences that a counsel
call (C-40, C-43, C-45) may reword stay marked, and the drafted persona answers stay marked as
production-blocking (DIG-590) until counsel rules.
"""

import re
from pathlib import Path

import pytest
from django.conf import settings

from apps.intake.tests.test_petition_frontend_copy import FRONTEND

ROOT = settings.BASE_DIR
C40 = "# DRAFT: counsel C-40"
C43 = "# DRAFT: counsel C-43 (DIG-590)"
C43_BLOCKING = "# DRAFT: counsel C-43 (DIG-590), production-blocking"
C45 = "# DRAFT: counsel C-45"
C49 = "# DRAFT: counsel C-49"
PERSONAS_TS = FRONTEND.parent / "e2e" / "fixtures" / "personas.ts"


def _lines(path: Path) -> list[str]:
    return path.read_text().splitlines()


def _marked(path: Path, pattern: str, mark: str, count: int = 1) -> None:
    """Every line matching `pattern` is directly under `mark`, and there are `count` of them."""
    lines = _lines(path)
    hits = [i for i, line in enumerate(lines) if re.match(pattern, line)]
    assert len(hits) == count, (path.name, pattern, len(hits))
    for i in hits:
        assert i > 0 and lines[i - 1].strip() == mark, (path.name, pattern, lines[i - 1 : i + 1])


def test_every_step_12_server_sentence_carries_its_counsel_mark():
    review = ROOT / "apps" / "intake" / "review.py"
    for name in (
        "GATE_AWARE_CONSEQUENCES",
        "GATE_AWARE_FRAUD",
        "DETAIL_COUNSELING",
        "DETAIL_COUNSELING_NOT_YET",
        "DETAIL_NOT_REQUIRED",
    ):
        _marked(review, rf"{name} = ", C40)
    for name in ("GATE_PAID_PREPARER", "DETAIL_PREPARER_NAME"):
        _marked(review, rf"{name} = ", C43)
    for name in ("GATE_UPL_ACKNOWLEDGED",):
        _marked(review, rf"{name} = ", C49)

    _marked(ROOT / "apps" / "forms" / "registry.py", r"FORM_101_NO_ESTIMATE = \(?", C45)

    petition = _lines(ROOT / "apps" / "intake" / "petition.py")
    first = next(i for i, line in enumerate(petition) if '("form_106dec",): "Form 106Dec",' in line)
    assert petition[first - 1].strip() == f"{C43}: the paid preparer's fills (4i-i)"


def test_every_drafted_answer_carries_its_counsel_mark():
    builders = ROOT / "apps" / "intake" / "tests" / "builders.py"
    seed = ROOT / "apps" / "intake" / "management" / "commands" / "seed_demo_data.py"
    for path in (builders, seed):
        _marked(path, r'\s+"credit_counseling": "certificate",', C40)
        _marked(path, r'\s+"aware_consequences": "yes",', C40)
        _marked(path, r'\s+"aware_fraud": "yes",', C40)
        _marked(path, r'\s+"paid_preparer": "no",', C43_BLOCKING)
    _marked(builders, r'\s+funds_available: str \| None = "no",', C45)
    _marked(seed, r'\s+"funds_available": "no",', C45, count=6)

    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here")
    ts = {
        "C40": "// DRAFT: counsel C-40",
        "C43": "// DRAFT: counsel C-43 (DIG-590), production-blocking",
    }
    _marked(PERSONAS_TS, r"\s+credit_counseling: 'certificate',", ts["C40"])
    _marked(PERSONAS_TS, r"\s+aware_consequences: 'yes',", ts["C40"])
    _marked(PERSONAS_TS, r"\s+aware_fraud: 'yes',", ts["C40"])
    _marked(PERSONAS_TS, r"\s+paid_preparer: 'no',", ts["C43"])
    _marked(PERSONAS_TS, r"\s+funds_available: 'no',", "// DRAFT: counsel C-45", count=6)


def test_every_persona_answers_step_12_and_line_17_as_i7_says():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here")
    text = PERSONAS_TS.read_text()
    lines = text.splitlines()

    start = next(
        i for i, line in enumerate(lines) if line.startswith("export const REVIEW_ANSWERS")
    )
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("};"))
    body = [line.strip() for line in lines[start + 1 : end] if not line.strip().startswith("//")]
    assert body == [
        "credit_counseling: 'certificate',",
        "aware_consequences: 'yes',",
        "aware_fraud: 'yes',",
        "paid_preparer: 'no',",
        "upl_acknowledged: 'yes',",
    ]
    assert "preparer_name" not in "\n".join(lines[start:end])

    review = [line.strip() for line in lines if "review:" in line]
    assert review.count("review: REVIEW_ANSWERS,") == 6
    assert sorted(set(review)) == ["review: PersonaReview;", "review: REVIEW_ANSWERS,"]
    assert review.count("review: PersonaReview;") == 1

    assert text.count("'not_yet'") == 1
    interface = text[text.index("export interface PersonaReview") :]
    interface = interface[: interface.index("\n}")]
    assert "'not_yet'" in re.search(r"credit_counseling:[^;]*;", interface).group(0)

    funds = [line.strip() for line in lines if "funds_available:" in line]
    assert funds.count("funds_available: 'no',") == 6
    assert sorted(set(funds)) == ["funds_available: 'no',", "funds_available: 'yes' | 'no';"]
    assert not any(line.strip() == "funds_available: 'yes'," for line in lines)
