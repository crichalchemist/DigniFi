"""Classify debts as dischargeable or non-dischargeable in Chapter 7."""

NON_DISCHARGEABLE_TYPES = {
    "student_loan": "11 U.S.C. § 523(a)(8) — requires adversary proceeding",
    "child_support": "11 U.S.C. § 523(a)(5) — domestic support obligation",
    "alimony": "11 U.S.C. § 523(a)(5) — domestic support obligation",
    "taxes": "11 U.S.C. § 523(a)(1) — certain tax debts",
    "restitution": "11 U.S.C. § 523(a)(6) — willful and malicious injury",
}


def classify_debt(debt) -> dict:
    reason = NON_DISCHARGEABLE_TYPES.get(debt.debt_type)
    proceeding_needed = debt.debt_type == "student_loan"
    return {
        "dischargeable": reason is None,
        "reason": reason or "",
        "proceeding_needed": proceeding_needed,
    }
