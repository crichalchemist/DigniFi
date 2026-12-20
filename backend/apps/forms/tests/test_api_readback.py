"""
The read-back: each persona's forms, built through the API, print what the seeded
persona's forms print (step 2 spec §7.6, DIG-140).

Business intent: the seeds write the database directly, so the oracle never sees a field
the API drops on the way in. The phone number and the "secured" flag were dropped that
way, and the filer signs every page under penalty of perjury. Each test sends one
persona's data, typed $0 amounts included, through the endpoints the wizard and the pages
after it call, then requires every form's stored values to equal the values built from
the seeded session.

It can't catch a page that sends a field under the wrong name, or never sends it: it
sends what this file sends (spec §10). Per-step vitest tests pin the names the server
expects.
"""

import json
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.serializers.json import DjangoJSONEncoder
from rest_framework.test import APIClient

from apps.districts.dated_tables import fill_date
from apps.districts.models import District
from apps.forms.models import GeneratedForm
from apps.forms.registry import build_parts, packet
from apps.forms.schema import load_schema
from apps.intake.management.commands.seed_demo_data import (
    PERSONAS,
    _affairs,
    _property_affairs,
    affairs_picked,
    asset_at,
    claim_links,
    debts_by_name,
)
from apps.intake.models import IncomeInfo, IntakeSession, SpouseIncome

User = get_user_model()

# These ask for the fee waiver on Form 101 line 8 (3f spec §10), so 103B is in their packets.
APPLIES = {"maria", "sarah"}

# No form is held back for any persona: Priya's 122A-1 and 122A-2 print with every line worked
# out (3h3), and the five personas below the median print 122A-1 as before.


# What each persona who answers Your Plans sends (E5), by creditor or counterparty name and
# written out here, not read from the seed: a seed that stored another choice would then print a
# different Form 108 than the API's, and this test would fail.
FORM_108_CHOICES = {
    "james": {"secured": {"Crestway Auto Credit": {"intention": "retain_reaffirm"}}},
    "priya": {"secured": {"Kestrel Auto Finance": {"intention": "retain_redeem"}}},
    "deshawn": {
        "secured": {
            "Harrowgate Home Loans": {
                "intention": "retain_explain",
                "explain": "I am current on the mortgage and will keep paying as agreed",
            }
        }
    },
    "andres": {
        "secured": {
            "Copperline Auto Finance": {
                "intention": "retain_explain",
                "explain": "My brother Mateo, the co-owner, keeps paying the loan.",
            }
        },
        "leases": {"Northlight Auto Leasing": {"assumed": "yes"}},
    },
}

# What each persona answers on step 10 (R-32, F1, F8), as the seed's _affairs arguments: line 4's
# kind and monthly figure, then line 6's (creditor, tick, monthly payment) rows. Written out here,
# not read from the seed, for the reason FORM_108_CHOICES is.
FORM_107_ANSWERS = {
    "maria": ("wages", Decimal("3200"), ()),
    "james": (
        "wages",
        Decimal("5833"),
        (
            ("Meridale National Bank", "credit_card", Decimal("200")),
            ("Crestway Auto Credit", "car", Decimal("350")),
        ),
    ),
    "priya": (
        "wages",
        Decimal("12000"),
        (
            ("Kestrel Auto Finance", "car", Decimal("450")),
            ("Silverpine Card Services", "credit_card", Decimal("500")),
        ),
    ),
    "deshawn": (
        "wages",
        Decimal("3500"),
        (("Harrowgate Home Loans", "mortgage", Decimal("1200")),),
    ),
    "sarah": ("wages", Decimal("2000"), ()),
    "andres": ("business", Decimal("4200"), ()),
}

# What each persona answers on step 11 (G1, PF-47), as the seed's _property_affairs arguments:
# whether they paid the credit counseling course's fee (line 16; Maria's and Sarah's was waived),
# then line 27's business or None. Written out here, not read from the seed, for the reason
# FORM_108_CHOICES is.
FORM_107_PART_2_ANSWERS = {
    "maria": (False, None),
    "james": (True, None),
    "priya": (True, None),
    "deshawn": (True, None),
    "sarah": (False, None),
    "andres": (
        True,
        {
            "name": "Rideshare and delivery driving",
            "street": "1418 Marquette Ave Apt 2",
            "city": "Aurora",
            "state": "IL",
            "zip": "60505",
            "nature": "Rideshare and delivery driving",
        },
    ),
}


def _step_bodies(data):
    """
    Each wizard step's session save, as the step's autosave body sends it: one PATCH per
    step. The spouse's income goes only while it is asked (spec §8.2), so a persona
    without one sends none. The payroll deductions go on the Take-home pay step, and the
    Income step sends every other key.
    """
    deduction_keys = (*IncomeInfo.DEDUCTION_FIELDS, "payroll_other_specify")

    def split(income):
        kept = {key: value for key, value in income.items() if key not in deduction_keys}
        deductions = {key: income[key] for key in deduction_keys if key in income}
        return kept, deductions

    income, deductions = split(data["income"])
    # Schedule I's answers go with the step that asks them (4c-R7): line 24 with the Expenses
    # step, every other key with the Income step.
    line_24 = {k: v for k, v in data["schedule_i"].items() if k.startswith("schedule_j_")}
    income_step = {
        "income_info": income,
        "household": {"members": data["household"]["members"]},
        "schedule_i_answers": {k: v for k, v in data["schedule_i"].items() if k not in line_24},
    }
    take_home_pay_step = {"income_info": deductions}
    if data["spouse_income"] is not None:
        spouse, spouse_deductions = split(data["spouse_income"])
        income_step["spouse_income"] = spouse
        take_home_pay_step["spouse_income"] = spouse_deductions
    return [
        {"debtor_info": data["debtor"], "household": {"county": data["household"]["county"]}},
        income_step,
        take_home_pay_step,
        {"expense_info": data["expenses"], "schedule_i_answers": line_24},
        # Every row, with its line, details and values, and every line answer, as 3b spec §4 saves.
        {"assets": data["assets"], "asset_lines": data["asset_lines"]},
    ]


def _sent(data):
    """Persona data as JSON carries it from the browser: amounts as decimal strings, dates as ISO."""
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder))


def _household_answers(session):
    """The marriage answer, county, household list and spouse's income the session holds."""
    spouse = getattr(session, "spouse_income", None)
    return {
        "marital_status": session.income_info.marital_status,
        "county": session.household.county,
        "members": session.household.get_members(),
        "spouse_income": (
            None
            if spouse is None
            else {field: getattr(spouse, field) for field in SpouseIncome.SOURCE_FIELDS}
        ),
    }


def _api_debt(row, session):
    """A debt as the Amounts Owed step sends it: the seed's `link` becomes `secured_by`, the id
    of the row at that A/B position, resolved once the assets are stored."""
    sent = {key: value for key, value in row.items() if key != "link"}
    if row.get("link") is not None:
        sent["secured_by"] = asset_at(session, row["link"]).pk
    return sent


def _api_contract(row, session):
    sent = {key: value for key, value in row.items() if key != "vehicle_link"}
    if row.get("vehicle_link") is not None:
        sent["vehicle_asset"] = asset_at(session, row["vehicle_link"]).pk
    return sent


def _api_codebtor(row, session):
    sent = {key: value for key, value in row.items() if key != "links"}
    sent["links"] = claim_links(session, row["links"])
    return sent


def _send_through_the_api(persona):
    """Enter the persona as a filer would, then Generate All. Returns (session id, form types)."""
    data = PERSONAS[persona]()
    # The typed $0 amounts this sends: each persona, and each spouse, typed every Income box,
    # $0 where they get none of that kind, so no box is left blank.
    assert all(data["income"][field] is not None for field in IncomeInfo.SOURCE_FIELDS)
    assert data["spouse_income"] is None or all(
        data["spouse_income"][field] is not None for field in SpouseIncome.SOURCE_FIELDS
    )
    # Line 3 is sent with the Expenses step, so the readback can't pass by leaving it unsent.
    assert data["expenses"]["expenses_include_others"] in ("yes", "no")
    client = APIClient()
    client.force_authenticate(User.objects.create_user(username=f"api_{persona}", password="pw"))

    district = District.objects.get(code="ilnd")
    created = client.post(
        "/api/intake/sessions/", {"district": district.pk, "current_step": 1}, format="json"
    )
    assert created.status_code == 201, created.data
    session_id = created.data["session"]["id"]
    session_url = f"/api/intake/sessions/{session_id}/"

    # Continue saves each step on its own. Rows go in the seed's order, so they get ids in
    # the same order as the seeded rows.
    for body in _step_bodies(data):
        response = client.patch(session_url, _sent(body), format="json")
        assert response.status_code == 200, (list(body), response.data)
    # A persona's lists go as the steps send them: its rows, then its answers (R16).
    session = IntakeSession.objects.get(pk=session_id)
    response = client.patch(
        session_url,
        _sent({"debts": [_api_debt(row, session) for row in data["debts"]]}),
        format="json",
    )
    assert response.status_code == 200, response.data
    # Continue on step 6 confirms scanned drafts (the personas have none).
    response = client.post(f"{session_url}update_step/", {"current_step": 7}, format="json")
    assert response.status_code == 200, response.data

    response = client.put(
        f"{session_url}contracts/",
        _sent([_api_contract(row, session) for row in data["contracts"]]),
        format="json",
    )
    assert response.status_code == 200, response.data
    answers = {"contracts_answer": data["claims"]["contracts_answer"]}
    response = client.patch(session_url, {"claim_answers": answers}, format="json")
    assert response.status_code == 200, response.data

    # Links are read after the contracts and debts are stored.
    response = client.put(
        f"{session_url}codebtors/",
        _sent([_api_codebtor(row, session) for row in data["codebtors"]]),
        format="json",
    )
    assert response.status_code == 200, response.data
    answers = {k: v for k, v in data["claims"].items() if k != "contracts_answer"}
    response = client.patch(session_url, {"claim_answers": answers}, format="json")
    assert response.status_code == 200, response.data

    # Form 101's own answers (steps 1, 5 and 7), through the session PATCH the steps send, so a
    # seed block the serializer would refuse fails here (PF2-T7-6).
    response = client.patch(session_url, {"petition_answers": data["petition"]}, format="json")
    assert response.status_code == 200, response.data

    # Form 108's choices (Your Plans, step 9), keyed by the ids the API gave the debts and the
    # contracts, found by name as the links are. Before Complete: a PATCH after it would reopen
    # the intake. Both top keys go, an empty one as {}, as the wizard's plansBody sends them.
    if persona in FORM_108_CHOICES:
        kinds = {"secured": "debt", "leases": "contract"}
        sent = {
            key: {
                str(claim_links(session, [(kind, name)])[0]["id"]): entry
                for name, entry in FORM_108_CHOICES[persona].get(key, {}).items()
            }
            for key, kind in kinds.items()
        }
        response = client.patch(session_url, {"intention_answers": sent}, format="json")
        assert response.status_code == 200, response.data

    # Step 10's answers (Form 107 lines 2 and 4-12), as its body sends them: line 6's answer
    # with its branch, and each line 6 row picked from Amounts Owed, so it carries that
    # creditor's id and address on this session, found by name (CODE-16). Before Complete.
    sent = affairs_picked(_affairs(*FORM_107_ANSWERS[persona]), debts_by_name(session))
    response = client.patch(session_url, _sent({"financial_affairs": sent}), format="json")
    assert response.status_code == 200, response.data

    # Step 11's answers (Form 107 lines 13-28), as its body sends them. Before Complete, which
    # waits for each of its lines (PF-47).
    paid, business = FORM_107_PART_2_ANSWERS[persona]
    sent = _property_affairs(fill_date(), counseling_fee_paid=paid, business=business)
    response = client.patch(session_url, _sent({"property_affairs": sent}), format="json")
    assert response.status_code == 200, response.data

    # The Filing fee step: Form 101 line 8, and 103B's own questions for a waiver filer. Before
    # Complete, which waits for it, and whose save would reopen a completed intake (DIG-623).
    response = client.put(f"{session_url}filing-fee/", _sent(data["filing_fee"]), format="json")
    assert response.status_code == 200, response.data
    # The Exempt property step's answers and claims in one PUT, as the step sends them. Before
    # Complete, which waits for it (DIG-623).
    exemptions = data["exemptions"]
    response = client.put(
        f"{session_url}exemptions/",
        {
            "line_1": exemptions["line_1"],
            "line_3": exemptions["line_3"],
            "funds_available": exemptions["funds_available"],
            "no_claims": exemptions["no_claims"],
            "claims": [
                {
                    "asset": asset_at(session, claim["position"]).pk,
                    "law": claim["law"],
                    "amount_kind": (
                        "dollars" if claim["amount"] is not None else "fair_market_value"
                    ),
                    "amount": None if claim["amount"] is None else str(claim["amount"]),
                    "short_description": claim["short"],
                }
                for claim in exemptions["claims"]
            ],
        },
        format="json",
    )
    assert response.status_code == 200, response.data

    # Complete Intake, then the means-test page, whose save reopens it (so Complete again). No
    # means-test call before Generate All: it works the test out from the stored intake (§5.6).
    response = client.post(f"{session_url}complete/")
    assert response.status_code == 200, response.data
    household_size = response.data["session"]["household"]["fee_waiver_household_size"]
    assert household_size is not None
    # Form 122A-2's page, after the exemptions page: the persona's answers, each vehicle claim
    # keyed by its Schedule A/B row and each debt's answers sent under its id. The save reopens
    # the intake, so Complete is pressed again after it.
    if "means_test" in data:
        answers = data["means_test"]["answers"]
        body = {
            **answers,
            "vehicle_claims": {
                f"asset-{asset_at(session, position).pk}": answer
                for position, answer in answers["vehicle_claims"].items()
            },
            "debts": [
                {
                    "id": claim_links(session, [("debt", name)])[0]["id"],
                    # the seed stores the count as text; the page sends a whole number or "60_or_more"
                    **{
                        key: (int(value) if key == "payments_left" and value.isdigit() else value)
                        for key, value in debt_answers.items()
                    },
                }
                for name, debt_answers in data["means_test"]["debts"].items()
            ],
        }
        response = client.put(f"{session_url}means-test/", body, format="json")
        assert response.status_code == 200, response.data
        response = client.post(f"{session_url}complete/")
        assert response.status_code == 200, response.data

    generated = client.post("/api/forms/generate_all/", {"session_id": session_id}, format="json")
    assert generated.status_code == 200, generated.data
    return (
        session_id,
        [form["form_type"] for form in generated.data["generated"]],
        generated.data["errors"],
    )


def _comparable(form_type, values):
    """
    One part's values, with each repeat group's rows in a fixed order.

    Schedule J line 2 is the one production repeat group; its rows come in the household
    list's stored order, the same on both sides. A group a later step binds to stored rows
    has no fixed order (DIG-164), so within one part it compares regardless of it. Across
    parts it doesn't: a group past its last slot puts its rows on the form part and its
    copies by position, so another order moves other rows to a copy. Each row keeps its own
    values together, so an amount that moves to another row differs.
    """
    fixed = dict(values)
    rows = {}
    for field in load_schema(form_type).fields:
        if field.repeat and field.row and field.pdf_field in fixed:
            cell = (field.binding or "", fixed.pop(field.pdf_field))
            rows.setdefault((field.repeat, field.row), []).append(cell)
    groups = {}
    for (group, _), cells in rows.items():
        groups.setdefault(group, []).append(sorted(cells))
    return fixed, {group: sorted(group_rows) for group, group_rows in groups.items()}


def _comparable_document(form_type, document):
    """
    A form's parts document, each part's values made comparable as _comparable does. An
    attached sheet's part has no values: its rows are compared as they are.
    """
    return {
        **document,
        "parts": [
            {**part, "values": _comparable(form_type, part["values"])} if "values" in part else part
            for part in document["parts"]
        ],
    }


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_forms_built_through_the_api_print_what_the_seeded_forms_print(persona):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, verbosity=0)
    seeded = IntakeSession.objects.get(user__username=f"demo_{persona}")

    session_id, form_types, errors = _send_through_the_api(persona)

    assert errors == []
    assert form_types == packet(seeded)
    assert ("form_103b" in form_types) is (persona in APPLIES)
    assert ("form_103a" in form_types) is (persona in {"deshawn", "andres"})
    stored = {
        form.form_type: json.loads(form.field_values)
        for form in GeneratedForm.objects.filter(session_id=session_id)
    }
    assert {
        form_type: _comparable_document(form_type, document)
        for form_type, document in stored.items()
    } == {
        form_type: _comparable_document(form_type, build_parts(form_type, seeded))
        for form_type in packet(seeded)
    }
    built = IntakeSession.objects.get(pk=session_id)
    # No form reads these yet, so compare the stored answers directly: a member the API
    # dropped would otherwise pass.
    assert _household_answers(built) == _household_answers(seeded)
