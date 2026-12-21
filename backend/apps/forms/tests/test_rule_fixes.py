"""
A refused letter or length links the filer to where they change the value (3a2 spec §4.5).

A derived value is fixed where its rule's input is entered (RULE_FIXES), an asked answer
on the step or page that asks it and a scanned value on /documents.
A constant links nowhere: a constant that can't print is DigniFi's defect, and
test_check.py's test_every_constant_prints keeps every constant printable.
"""

import ast
import re

import pytest
from django.conf import settings

from apps.eligibility.cmi import IncomeNotSplit
from apps.forms.registry import get_all_form_types
from apps.forms.schema import FieldSpec, load_schema
from apps.forms.services.answer_records import record_step
from apps.forms.services.derivations import _AFFAIRS_RULES, DERIVATIONS, RULE_FIXES
from apps.forms.services.fill_resolver import binding_fix, fix_for
from apps.forms.views import IntakeNotFinished

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"


def _wizard_steps():
    """
    The keys of WIZARD_STEPS in frontend/src/constants/wizardSteps.ts: what /intake?step=
    opens.
    """
    steps = (FRONTEND / "constants" / "wizardSteps.ts").read_text()
    return set(re.findall(r"key: '(\w+)'", steps))


def _pages():
    """
    The pages the forms dashboard links a refusal to: the keys of PAGE_LINK_LABELS in
    frontend/src/pages/FormDashboard.tsx.
    """
    dashboard = (FRONTEND / "pages" / "FormDashboard.tsx").read_text()
    labels = re.search(r"const PAGE_LINK_LABELS[^{]*\{(.*?)\};", dashboard, re.DOTALL)[1]
    return set(re.findall(r"'(/[^']*)':", labels))


def _routes():
    """
    The routes frontend/src/App.tsx serves: each `<Route path="/x" element={<Page />} />` whose
    element is not a `<Navigate>` or the `<MeansTestRedirect>`, which is one. A redirect is no served route: a link to one lands on its
    target, and a page the dashboard links must be a page. The pattern reads one `<Route ...>`
    line at a time, so a wrapped line drops its route (the floor test says so).
    """
    app = (FRONTEND / "App.tsx").read_text()
    return set(
        re.findall(r'<Route path="(/[^":]*)" element=\{<(?!Navigate\b|MeansTestRedirect\b)', app)
    )


def _sheet_column_fixes():
    """binding_fix of every sheet column's binding and of each binding it covers."""
    return [
        binding_fix(b)
        for form_type in get_all_form_types()
        for group in load_schema(form_type).groups.values()
        if group.sheet is not None
        for column in group.sheet.columns
        for b in (column.binding, *(column.covers or ()))
    ]


def _constant(value):
    """
    A string constant, or the string branches of a conditional, recursively; else nothing. A
    branch that is no string, such as None, adds nothing.
    """
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        return {value.value}
    if isinstance(value, ast.IfExp):
        branches = (_constant(value.body) or set()) | (_constant(value.orelse) or set())
        return branches or None
    return None


def _f_string(value):
    """Whether the value is an f-string, or a conditional with one as a branch, recursively."""
    if isinstance(value, ast.JoinedStr):
        return True
    if isinstance(value, ast.IfExp):
        return _f_string(value.body) or _f_string(value.orelse)
    return False


def _target_name(target):
    return getattr(target, "id", None) or getattr(target, "attr", None)


def _local_functions(tree):
    """Each function the module defines, nested ones included, by name."""
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }


def _namedtuple_fields(tree):
    """Each namedtuple the module assigns from a constant field string, to its field names."""
    fields = {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)):
            continue
        func = node.value.func
        if _target_name(func) != "namedtuple" or len(node.value.args) < 2:
            continue
        spec = node.value.args[1]
        if isinstance(spec, ast.Constant) and isinstance(spec.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    fields[target.id] = spec.value.replace(",", " ").split()
    return fields


def _named_steps_and_pages():
    """
    The steps and pages the backend's code names as a fix, by clause (a) to (f), each
    {"step": set, "page": set}: only string constants are collected, so `step=None`, an int
    and a non-fix `STEP = 0.5` are skipped. Every apps/**/*.py outside tests and migrations is
    read. An f-string in a step or page slot, a conditional's branch included, fails the walk:
    its text can't be checked.

    (a) a `step=` or `page=` keyword in any call; (b) the second positional argument of Gap or
    ClaimStepGap; (c) a value assigned to a name or attribute `step`, `STEP`, `page` or `PAGE`
    (a conditional's string branches too); (d) the value under a constant "step" or "page" key of a
    dict literal; (e) what a call by bare name passes, by keyword or position, to a parameter
    named `step` or `page` of a function the same module defines; (f) the constant at a field
    named `step` or `page` in a call of a namedtuple the same module assigns.

    Not read here: PETITION_STEP_OF_KEY (test_answer_records.py); _PETITION_FIXES and
    _AFFAIRS_FIXES, which are spread into RULE_FIXES and checked by
    test_every_fix_is_a_step_or_page_the_dashboard_links; record_step's branches
    (test_every_step_a_namespace_names_is_a_wizard_step); the List of Creditors' per-entry
    steps, the (rows, step) pairs of `sources` in fill_resolver.creditor_entries. A comparison
    such as `g.step == "debtor_info"` is no link and is not read.
    """
    found = {c: {"step": set(), "page": set()} for c in "abcdef"}
    unchecked = set()

    def add(path, clause, kind, value):
        if value is None:
            return
        if _f_string(value):
            where = path.relative_to(settings.BASE_DIR)
            unchecked.add(f"{where}:{value.lineno} ({clause}) {kind}")
        constants = _constant(value)
        if constants:
            found[clause][kind] |= constants

    for path in (settings.BASE_DIR / "apps").rglob("*.py"):
        if {"tests", "migrations"} & set(path.parts):
            continue
        tree = ast.parse(path.read_text())
        functions = _local_functions(tree)
        tuples = _namedtuple_fields(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for keyword in node.keywords:
                    if keyword.arg in ("step", "page"):
                        add(path, "a", keyword.arg, keyword.value)
                name = _target_name(node.func)
                if name in ("Gap", "ClaimStepGap") and len(node.args) > 1:
                    add(path, "b", "step", node.args[1])
                if isinstance(node.func, ast.Name) and node.func.id in functions:
                    params = [a.arg for a in functions[node.func.id].args.args]
                    for kind in ("step", "page"):
                        if kind in params and params.index(kind) < len(node.args):
                            add(path, "e", kind, node.args[params.index(kind)])
                        for keyword in node.keywords:
                            if keyword.arg == kind and kind in params:
                                add(path, "e", kind, keyword.value)
                if isinstance(node.func, ast.Name) and node.func.id in tuples:
                    for kind in ("step", "page"):
                        if kind in tuples[node.func.id]:
                            at = tuples[node.func.id].index(kind)
                            if at < len(node.args):
                                add(path, "f", kind, node.args[at])
            elif isinstance(node, ast.Assign | ast.AnnAssign):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    name = _target_name(target)
                    if name in ("step", "STEP"):
                        add(path, "c", "step", node.value)
                    elif name in ("page", "PAGE"):
                        add(path, "c", "page", node.value)
            elif isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values, strict=True):
                    if isinstance(key, ast.Constant) and key.value in ("step", "page"):
                        add(path, "d", key.value, value)
    assert not unchecked, f"an f-string step or page this walk can't check: {sorted(unchecked)}"
    return found


def _raises_precondition(node):
    """
    Whether the node calls PreconditionMissing, by its name or as an attribute, such as
    registry.PreconditionMissing.
    """
    return isinstance(node, ast.Call) and (
        getattr(node.func, "id", None) == "PreconditionMissing"
        or getattr(node.func, "attr", None) == "PreconditionMissing"
    )


def _precondition_fixes():
    """
    The step or page each call of PreconditionMissing in the backend's code names, as a fix,
    read from its source, so a new place that raises one is checked too. A call by its name or
    as an attribute (registry.PreconditionMissing(...)) is read; one under an import alias isn't.
    """
    fixes, unread = [], []
    for path in (settings.BASE_DIR / "apps").rglob("*.py"):
        if {"tests", "migrations"} & set(path.parts):
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if not _raises_precondition(node):
                continue
            for kind, position in (("step", 1), ("page", 2)):
                value = next((k.value for k in node.keywords if k.arg == kind), None)
                if value is None and len(node.args) > position:
                    value = node.args[position]
                if isinstance(value, ast.Constant):
                    fixes.append({kind: value.value})
                elif value is not None:
                    unread.append(f"{path.name}:{node.lineno}")
    assert unread == [], "a step or page this test can't read"
    return fixes


def _field(source, rule=None, binding=None, ingest_key=None, value=None):
    return FieldSpec(
        pdf_field="Debtor1.Last name",
        type="text",
        source=source,
        page=1,
        label="Last name",
        required=False,
        conditional_on=None,
        value=value,
        rule=rule,
        ingest_key=ingest_key,
        binding=binding,
        repeat=None,
        repeat_capacity=None,
        row=None,
        legal_review=False,
    )


def test_every_refusal_names_where_to_fix_it():
    printed_rules = {
        field.rule
        for form_type in get_all_form_types()
        for field in load_schema(form_type).fields
        if field.source == "derived" and field.type in ("text", "choice")
    }
    assert printed_rules - RULE_FIXES.keys() == set()
    for rule, fix in RULE_FIXES.items():
        assert rule in DERIVATIONS, rule
        assert len(fix) <= 1, rule


def test_every_fix_is_a_step_or_page_the_dashboard_links():
    # Read from the frontend itself, so a step key or a PAGE_LINK_LABELS page, renamed on one
    # side only, fails here: the dashboard would otherwise drop the link and tell the filer to
    # try again.
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    targets = {"step": _wizard_steps(), "page": _pages()}
    # Every fix a refusal can carry: each rule's, each text or combo binding's on the forms
    # (a scan's), and
    # each one an exception names itself: a missing precondition's, wherever it is raised,
    # income not entered by source and an unfinished intake.
    preconditions = _precondition_fixes()
    assert preconditions  # Forms 101 and 121 need a debtor and an SSN
    assert {"step": "filing_fee"} in preconditions  # line 8 and 103B's own questions
    fixes = [
        *RULE_FIXES.values(),
        *(
            fix_for(f)
            for form_type in get_all_form_types()
            for f in load_schema(form_type).fields
            if f.type in ("text", "choice")
        ),
        *preconditions,
        {"step": IncomeNotSplit.step},
        {"page": IntakeNotFinished.page},
        *_sheet_column_fixes(),
        # A derived box stays out: fix_for on a derived checkbox may have no RULE_FIXES entry.
        *(
            binding_fix(f.binding)
            for form_type in get_all_form_types()
            for f in load_schema(form_type).fields
            if f.source != "derived" and f.binding
        ),
    ]
    unlinked = [fix for fix in fixes for kind, target in fix.items() if target not in targets[kind]]
    assert unlinked == []


def test_the_route_pattern_reads_every_route():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    assert (
        len(_routes()) >= 7
    ), "the route pattern read fewer routes than App.tsx serves; a <Route> line may have wrapped"


def test_no_refusal_names_a_retired_page():
    # The Filing fee and Exempt property steps are wizard steps: a refusal that still named
    # their addresses would send the filer to a redirect instead of the step.
    for clause, found in _named_steps_and_pages().items():
        assert not found["page"] & {"/filing-fee", "/exemptions"}, clause


def test_every_page_the_dashboard_links_is_a_route_the_app_serves():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    assert _pages()
    assert _pages() <= _routes(), _pages() - _routes()


def test_every_step_and_page_the_backend_names_is_one_the_app_serves():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    steps, pages = _wizard_steps(), _pages()
    for clause, found in _named_steps_and_pages().items():
        assert found["step"] | found["page"], f"clause ({clause}) found no constant"
        assert found["step"] <= steps, (clause, found["step"] - steps)
        assert found["page"] <= pages, (clause, found["page"] - pages)


def test_the_dashboards_form_types_are_the_registrys():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    types = (FRONTEND / "types" / "api.ts").read_text()
    union = re.search(r"export type FormType =(.*?);", types, re.DOTALL)[1]
    dashboard = set(re.findall(r"'(\w+)'", union))
    assert dashboard == set(get_all_form_types())
    assert len(dashboard) == 21 == len(get_all_form_types())


@pytest.mark.parametrize(
    "source,raises",
    [
        ("PreconditionMissing('x', step='nope')", True),
        ("registry.PreconditionMissing('x', step='nope')", True),
        ("registry.packet(session)", False),
    ],
    ids=["by_name", "as_an_attribute", "another_call"],
)
def test_a_precondition_is_read_by_its_name_or_as_an_attribute(source, raises):
    assert _raises_precondition(ast.parse(source, mode="eval").body) is raises


@pytest.mark.parametrize(
    "rule,fix",
    [
        ("last_name", {"step": "debtor_info"}),
        ("family_size", {"step": "income_info"}),  # the household list is on the Income step
        ("county", {"step": "debtor_info"}),  # chosen on Your Information since 3e1
        ("cmi", {"step": "income_info"}),
        ("filer_cmi", {"step": "income_info"}),
        ("spouse_cmi", {"step": "income_info"}),
        ("schedule_i_income_total_spouse", {"step": "income_info"}),
        ("schedule_j_monthly_net_income", {"step": "income_info"}),  # the earlier of two
        ("schedule_j_utilities_label", {"step": "expense_info"}),
        ("schedule_j_electricity_heat_gas", {"step": "expense_info"}),
        ("schedule_j_water_sewer_garbage", {"step": "expense_info"}),
        ("schedule_j_phone_internet_cable", {"step": "expense_info"}),
        ("schedule_j_life_insurance", {"step": "expense_info"}),
        ("schedule_j_health_insurance", {"step": "expense_info"}),
        ("fee_waiver_monthly_expenses", {"step": "expense_info"}),  # 103B line 6 is J 22c
        ("ab_line_28_text", {"step": "assets"}),
        ("ab_line_28_federal", {"step": "assets"}),
        ("ab_line_29_divorce_settlement", {"step": "assets"}),
        ("ab_line_53_text", {"step": "assets"}),
        ("total_business_property", {"step": "assets"}),  # lines 59, Part 5
        ("total_farm_property", {"step": "assets"}),  # line 60, Part 6
        ("ab_line_2", {"step": "assets"}),
        ("ab_line_45", {"step": "assets"}),
        ("ab_line_52", {"step": "assets"}),
        ("ab_has_4", {"step": "assets"}),
        ("total_debts", {"step": "debts"}),
        # 3c4: a payment's amount is entered on its debt or lease (§8.1)
        *[
            (rule, {"step": "debts"})
            for rule in (
                "schedule_j_rent_or_mortgage",
                "schedule_j_additional_mortgage",
                "schedule_j_vehicle_payment",
                "schedule_j_vehicle_2_payment",
                "schedule_j_installment_c",
                "schedule_j_installment_d",
                "schedule_j_installment_c_words",
                "schedule_j_installment_d_words",
                "schedule_j_other_property_mortgages",
            )
        ],
        # 3c5: Schedule H line 2's text boxes read the Codebtors step's community answers
        *[
            (rule, {"step": "codebtors"})
            for rule in (
                "schedule_h_community_state",
                "schedule_h_spouse_name",
                "schedule_h_spouse_street",
                "schedule_h_spouse_city",
                "schedule_h_spouse_state",
                "schedule_h_spouse_zip",
            )
        ],
        ("fee_waiver_noncash_kinds", {"step": "income_info"}),  # 103B line 3 reads 8f
        ("fee_waiver_installments_explanation", {"step": "filing_fee"}),
        ("fee_waiver_others_covered_who", {"step": "filing_fee"}),
        ("district_name", {}),  # the district list is DigniFi's
        ("line13a_median_income", {}),  # the median table is DigniFi's
        *[
            (f"schedule_i_{n}_{c}", {"step": "take_home_pay"})
            for n in (
                "payroll_tax",
                "payroll_mandatory_retirement",
                "payroll_voluntary_retirement",
                "payroll_retirement_loan",
                "payroll_insurance",
                "payroll_support",
                "payroll_union_dues",
                "payroll_other",
                "total_deductions",
            )
            for c in ("debtor1", "spouse")
        ],
        ("schedule_i_payroll_other_specify", {"step": "take_home_pay"}),
        # A rule that reads income and take-home pay links to the earlier of the two steps (§9).
        ("schedule_i_take_home_pay_debtor1", {"step": "income_info"}),
        ("schedule_i_take_home_pay_spouse", {"step": "income_info"}),
        ("schedule_i_income_total", {"step": "income_info"}),
        ("schedule_j_total_income", {"step": "income_info"}),
        ("schedule_i_other_income_label", {"step": "income_info"}),
        ("schedule_i_business_rental_net_debtor1", {"step": "income_info"}),
        ("schedule_i_interest_spouse", {"step": "income_info"}),
        ("schedule_i_assistance_debtor1", {"step": "income_info"}),
        ("schedule_i_assistance_specify", {"step": "income_info"}),
        # 4c: line 11 is asked on the Income step; line 12, 103B line 8 and J 23a read it there
        ("schedule_i_line_11_amount", {"step": "income_info"}),
        ("schedule_i_line_12", {"step": "income_info"}),
        ("fee_waiver_line_8_amount", {"step": "income_info"}),
        # 4i-c: Schedule C line 2.1 adds the dollar claims the Exempt property step asks
        ("schedule_c_column_c_total", {"step": "exemptions"}),
    ],
)
def test_a_rule_links_to_where_its_input_is_entered(rule, fix):
    assert RULE_FIXES[rule] == fix


@pytest.mark.parametrize(
    "field,fix",
    [
        (_field("derived", rule="last_name"), {"step": "debtor_info"}),
        (_field("asked", binding="household.dependents[].relationship"), {"step": "income_info"}),
        (_field("ingested", ingest_key="paystub.employer_name"), {"page": "/documents"}),
        (_field("db_aggregate", ingest_key="paystub.employer_name"), {"page": "/documents"}),
        (_field("asked", binding="petition.name_suffix"), {"step": "debtor_info"}),
        (_field("asked", binding="affairs.l13_answer"), {"step": "last_few_years_2"}),
        (_field("asked", binding="affairs.l6_rows[].name"), {"step": "last_few_years_1"}),
        (_field("constant", value="Individual"), {}),
        (_field("signature"), {}),
    ],
    ids=[
        "derived",
        "household",
        "ingested",
        "db_aggregate",
        "petition",
        "affairs",
        "affairs_lines_1_12",
        "constant",
        "signature",
    ],
)
def test_a_refusal_sends_the_filer_to_where_the_value_came_from(field, fix):
    assert fix_for(field) == fix


def test_no_fix_names_a_route_the_app_no_longer_serves():
    assert binding_fix("sofa.creditor_payments[].creditor_name") == {}
    assert {"page": "/sofa"} not in RULE_FIXES.values()
    assert binding_fix("answer:form_107.q1") == {}
    schemas = [load_schema(form_type) for form_type in get_all_form_types()]
    # fix_for reads RULE_FIXES for a derived field, and a derived checkbox may have no entry.
    fixes = [
        *RULE_FIXES.values(),
        *(
            fix_for(f)
            for schema in schemas
            for f in schema.fields
            if f.type in ("text", "choice") or f.source != "derived"
        ),
        *_sheet_column_fixes(),
    ]
    assert [f for f in fixes if f.get("page", "").startswith(("/ask", "/sofa"))] == []


def test_changing_a_refusals_fix_leaves_the_map_alone():
    fix = fix_for(_field("derived", rule="last_name"))
    fix["step"] = "review"
    assert RULE_FIXES["last_name"] == {"step": "debtor_info"}


def test_each_form_107_rule_links_to_the_step_that_asks_its_line():
    # R-14: a refusal from a line 13-28 rule must open step 11, where the line is asked;
    # sending it to step 10 strands the filer on the wrong step.
    assert RULE_FIXES["affairs_line_26_no"] == {"step": "last_few_years_2"}
    assert RULE_FIXES["affairs_line_5_no"] == {"step": "last_few_years_1"}
    assert RULE_FIXES["form_107_line_3_no"] == {"step": "codebtors"}
    for name in _AFFAIRS_RULES:
        match = re.match(r"affairs_(?:line_|l)(\d+)_", name)
        if match:
            assert RULE_FIXES[name] == {"step": record_step(f"affairs.l{match[1]}_answer")}, name
