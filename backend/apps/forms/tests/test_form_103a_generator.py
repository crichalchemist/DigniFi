"""
Form 103A's schema and its addendum rows are written by a tool, never by hand (forms step 4h,
R-21, R-23).

Business intent: a hand edit to one of Form 103A's bindings would be undone by the next run of
build_form_103a.py, or kept while the tool's table changed, and the filer's payment schedule could
then print in a box the tool never checked. This test fails on any difference between what the
tool writes and what is committed. Where each box belongs is judged by test_form_103a_schema.py
and tier 1.
"""

import importlib.util
import json

from django.conf import settings

ROOT = settings.BASE_DIR.parent
TOOLS = ROOT / "data/forms/field_index/tools"
ADDENDUM = ROOT / "data/forms/field_index/audit/step2_verification.json"
SCHEMAS = ROOT / "data/forms/schemas"


def _tool():
    spec = importlib.util.spec_from_file_location("build_form_103a", TOOLS / "build_form_103a.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_schema_and_rows_are_what_the_tool_writes():
    tool = _tool()

    schema, rows = tool.build()

    committed = (SCHEMAS / "form_103a.json").read_text()
    assert json.loads(committed) == schema
    # Bytes too: a hand reformat would pass the parsed comparison and churn the next run.
    assert committed == tool.dumps(schema)
    addendum_text = ADDENDUM.read_text()
    addendum = json.loads(addendum_text)
    assert [r for r in addendum if tool.owned(r)] == rows
    # R-21's 14 bindings, one row each.
    assert len(rows) == 14
    assert addendum_text == tool.merged_text(addendum_text, rows)
    # R1-22: the run sits right after Schedule C's rows and before Form 101A's.
    schemas = [r["schema"] for r in addendum]
    first = schemas.index("form_103a")
    assert schemas[first - 1] == "schedule_c"
    assert schemas[first + len(rows)] == "form_101a"
