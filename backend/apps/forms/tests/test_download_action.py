"""
Download fills the official template: the filer's current answers until a form
is filed, and exactly what was filed afterwards (spec §5.5).
"""

import json
import logging
from unittest.mock import patch

import pymupdf
import pytest
from django.urls import reverse

from apps.forms.checks import validate_form
from apps.forms.schema import load_schema
from apps.forms.services.pdf_filler import PDFFormFiller, TemplateHasNoForm, UnknownField
from apps.forms.tests.pdf_readback import read_drawn, read_sheets
from apps.forms.views import FILED_ON_EARLIER_REVISION
from apps.intake.tests.builders import answer_financial_affairs


def _download(client, form):
    return client.get(reverse("generated-forms-download", kwargs={"pk": form.pk}))


def _printed(response, full_name):
    """What the downloaded Form 121 prints in each widget of that name."""
    return {w.value for w in read_drawn("form_121", response.content) if w.full_name == full_name}


def _prepare(endpoint, client, form):
    """The single-form call: Generate or Download of the one form."""
    if endpoint == "download":
        return _download(client, form)
    return client.post(
        "/api/forms/generate/",
        {"session_id": form.session.id, "form_type": form.form_type},
        format="json",
    )


def _rename_filer(form, first_name):
    debtor = form.session.debtor_info
    debtor.first_name = first_name
    debtor.save()


def test_download_streams_the_filled_form(api_client_authed, generated_form_factory):
    form = generated_form_factory(status="generated")
    response = _download(api_client_authed, form)
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"] == 'attachment; filename="form_121.pdf"'
    assert _printed(response, "Debtor1.First name") == {"Maria"}
    form.refresh_from_db()
    assert form.status == "downloaded"


def test_unfiled_form_prints_the_filers_current_answers(api_client_authed, generated_form_factory):
    form = generated_form_factory(status="downloaded")
    form.field_values = json.dumps({"Debtor1.First name": "Maria"})
    form.save()
    _rename_filer(form, "Marisol")

    response = _download(api_client_authed, form)

    assert _printed(response, "Debtor1.First name") == {"Marisol"}
    form.refresh_from_db()
    (part,) = json.loads(form.field_values)["parts"]
    assert part["values"]["Debtor1.First name"] == "Marisol"


# a 06/24 box, which the live template lacks
_FILED_ON_06_24 = json.dumps({"Debtor1.First name": "Jane"})
_EARLIER_REVISION_LOG = "filed form_101 on an earlier template revision"
# A row filed on 06/24 stores that template's own hash, never "" (_store always wrote one): a
# stand-in hash that is not the live template's, so the tests judge the hash comparison itself.
_HASH_OF_06_24 = "0" * 64
# The 11/26 template's hash, the stored template_version of a Form 101 filed before 4i-0. Kept
# here, not imported from migration 0010, so this test says which edition it means.
_HASH_OF_11_26 = "f9b8f6b2d11540fce286914c153003aa058ca125b6171e78f3bb440f810c5950"
# Box names 11/26 and 12/26 share (line 1's first name, page 2's header), so these values would
# still draw on 12/26: only the stored hash refuses them.
_FILED_ON_11_26 = json.dumps(
    {
        "version": 2,
        "parts": [{"kind": "form", "values": {"First name": "Jane", "First Name": "Jane"}}],
    }
)


def _filed_form_101(factory, status="filed", values=_FILED_ON_11_26, version=_HASH_OF_11_26):
    form = factory(status=status)
    form.form_type = "form_101"
    form.field_values = values
    form.template_version = version
    form.save()
    return form


def test_a_form_filed_on_the_06_24_revision_downloads_as_a_422_naming_the_revision_and_keeps_its_values(
    api_client_authed, generated_form_factory, caplog
):
    # B62, DIG-155: a filed row keeps what it was filed with, and the retired template's box
    # names are no widget of the current one, so the filer is told it can no longer be printed.
    form = generated_form_factory(status="filed")
    form.form_type = "form_101"
    form.field_values = _FILED_ON_06_24
    form.template_version = _HASH_OF_06_24
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", "error": FILED_ON_EARLIER_REVISION}
    assert FILED_ON_EARLIER_REVISION == (
        "This form was filed on an older version of Form 101. "
        "DigniFi can no longer print it. Keep the copy you gave the court."
    )
    assert _EARLIER_REVISION_LOG in caplog.text
    # The warning names neither the filer's answer nor the box it was stored under
    assert "Jane" not in caplog.text
    assert "Debtor1.First name" not in caplog.text
    form.refresh_from_db()
    assert form.field_values == _FILED_ON_06_24
    assert form.status == "filed"


def test_a_06_24_form_filed_as_parts_is_the_same_422_and_keeps_its_values(
    api_client_authed, generated_form_factory, caplog
):
    parts = json.dumps(
        {"version": 2, "parts": [{"kind": "form", "values": {"Debtor1.First name": "Jane"}}]}
    )
    form = generated_form_factory(status="filed")
    form.form_type = "form_101"
    form.field_values = parts
    form.template_version = _HASH_OF_06_24
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", "error": FILED_ON_EARLIER_REVISION}
    assert _EARLIER_REVISION_LOG in caplog.text
    assert "Jane" not in caplog.text
    assert "Debtor1.First name" not in caplog.text
    form.refresh_from_db()
    assert form.field_values == parts


def test_a_form_101_filed_on_the_11_26_edition_is_refused_before_it_is_drawn(
    api_client_authed, generated_form_factory, caplog
):
    # Owner R8 (4i-0): what was filed was drawn on 11/26's page art, so it is never redrawn on
    # 12/26's, though every stored key is still a box of 12/26.
    assert PDFFormFiller().fill("form_101", json.loads(_FILED_ON_11_26))  # it would draw
    form = _filed_form_101(generated_form_factory)
    with (
        patch.object(PDFFormFiller, "check") as check,
        patch.object(PDFFormFiller, "fill") as fill,
    ):
        response = _download(api_client_authed, form)
    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", "error": FILED_ON_EARLIER_REVISION}
    # check() runs inside fill() today; neither may run, even if a later change calls check()
    # directly before drawing
    check.assert_not_called()
    fill.assert_not_called()
    assert _EARLIER_REVISION_LOG in caplog.text
    assert "Jane" not in caplog.text
    assert "First name" not in caplog.text
    form.refresh_from_db()
    assert (form.status, form.field_values, form.template_version) == (
        "filed",
        _FILED_ON_11_26,
        _HASH_OF_11_26,
    )


def test_a_filed_form_101_with_no_stored_template_version_is_refused(
    api_client_authed, generated_form_factory
):
    # R8: values stored before the column was written name no edition, so none is assumed.
    form = _filed_form_101(generated_form_factory, version="")
    with patch.object(PDFFormFiller, "fill") as fill:
        response = _download(api_client_authed, form)
    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", "error": FILED_ON_EARLIER_REVISION}
    fill.assert_not_called()
    form.refresh_from_db()
    assert (form.field_values, form.template_version) == (_FILED_ON_11_26, "")


def test_a_form_101_filed_on_the_live_edition_downloads_what_was_filed(
    api_client_authed, generated_form_factory
):
    # Guard: R8 never refuses the normal path. Generate stamps the live hash (_store).
    form = generated_form_factory(status="generated")
    form.form_type = "form_101"
    form.save()
    regenerate = reverse("generated-forms-regenerate", kwargs={"pk": form.pk})
    mark_filed = reverse("generated-forms-mark-filed", kwargs={"pk": form.pk})
    assert api_client_authed.post(regenerate).status_code == 200
    assert api_client_authed.post(mark_filed).status_code == 200
    form.refresh_from_db()
    assert form.template_version == load_schema("form_101").template_version
    _rename_filer(form, "Marisol")  # the filer's later edit
    response = _download(api_client_authed, form)
    assert response.status_code == 200
    drawn = read_drawn("form_101", response.content)
    assert {w.value for w in drawn if w.full_name in ("First name", "First Name")} == {"Maria"}


def test_a_form_101_prepared_on_11_26_and_marked_filed_after_the_switch_is_refused(
    api_client_authed, generated_form_factory
):
    # G3: Mark as Filed outside the means pair only flips the status and never re-stamps the
    # hash, so the row is an 11/26 filing.
    form = _filed_form_101(generated_form_factory, status="generated")
    mark_filed = reverse("generated-forms-mark-filed", kwargs={"pk": form.pk})
    marked = api_client_authed.post(mark_filed)
    assert (marked.status_code, marked.data["status"]) == (200, "filed")
    with patch.object(PDFFormFiller, "fill") as fill:
        response = _download(api_client_authed, form)
    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", "error": FILED_ON_EARLIER_REVISION}
    fill.assert_not_called()
    form.refresh_from_db()
    assert form.template_version == _HASH_OF_11_26


def test_a_filed_form_101_with_nothing_stored_is_drawn_from_the_intake_on_the_live_edition(
    api_client_authed, generated_form_factory
):
    # Guard, Ruling 4i0-2: with nothing stored there is no earlier filing to redraw.
    form = _filed_form_101(generated_form_factory, values="", version="")
    response = _download(api_client_authed, form)
    assert response.status_code == 200
    drawn = read_drawn("form_101", response.content)
    assert {w.value for w in drawn if w.full_name == "First name"} == {"Maria"}
    form.refresh_from_db()
    assert form.status == "filed"
    assert form.template_version == load_schema("form_101").template_version
    assert json.loads(form.field_values)["version"] == 2


def test_a_form_101_filed_on_the_live_template_with_an_unknown_box_is_a_logged_500(
    api_client_authed, generated_form_factory, caplog
):
    # PF2-9: the stored hash is the live template's, so an unknown key is a defect in
    # DigniFi's index, never a retired revision. It must not tell the filer the form can
    # never be printed, and it is logged (type only) for us.
    form = generated_form_factory(status="filed")
    form.form_type = "form_101"
    form.field_values = _FILED_ON_06_24
    form.template_version = load_schema("form_101").template_version
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 500
    assert response.data == {
        "form_type": "form_101",
        "error": "This form couldn't be prepared. Please try again later.",
    }
    assert "UnknownField" in caplog.text
    assert _EARLIER_REVISION_LOG not in caplog.text
    form.refresh_from_db()
    assert form.field_values == _FILED_ON_06_24
    assert form.status == "filed"


def test_another_form_filed_with_a_box_its_template_lacks_stays_the_generic_500(
    api_client_authed, generated_form_factory, caplog
):
    # Only Form 101 has a retired revision: any other form's unknown box is a fault.
    form = generated_form_factory(status="filed")
    form.form_type = "schedule_h"
    form.field_values = _FILED_ON_06_24
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 500
    assert response.data == {
        "form_type": "schedule_h",
        "error": "This form couldn't be prepared. Please try again later.",
    }
    assert "UnknownField" in caplog.text


def test_an_unfiled_form_101_whose_fill_names_an_unknown_box_is_the_generic_500(
    api_client_authed, generated_form_factory, caplog
):
    # The revision refusal belongs to a filed row alone: an unfiled one is a fault.
    form = generated_form_factory(status="downloaded")
    form.form_type = "form_101"
    form.save()

    with patch.object(PDFFormFiller, "fill", side_effect=UnknownField("form_101", ["X"])):
        response = _download(api_client_authed, form)

    assert response.status_code == 500
    assert response.data == {
        "form_type": "form_101",
        "error": "This form couldn't be prepared. Please try again later.",
    }
    assert "UnknownField" in caplog.text


def test_an_unfiled_form_never_meets_the_revision_refusal(
    api_client_authed, generated_form_factory
):
    # An unfiled row is resolved fresh from the intake, so stored values never decide it.
    form = generated_form_factory(status="downloaded")
    form.form_type = "form_101"
    form.field_values = _FILED_ON_06_24
    form.template_version = _HASH_OF_11_26
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    form.refresh_from_db()
    # an unfiled row is resolved fresh and re-stamped
    assert form.template_version == load_schema("form_101").template_version


_FILED_SHEET = [
    # Schedule A/B's fifth and sixth vehicles, on its attached sheet, under the filer's name.
    ("Maria Torres", (("3.5", "Volvo", "500.00"), ("3.6", "Kia", "600.00")))
]


@pytest.mark.slow
@pytest.mark.parametrize(
    "form_type, parts, box, printed, sheets",
    [
        ("form_121", ["form"], "Debtor1.First name", {(None, "Maria")}, []),
        # Schedule D's sixth row prints on a copy of page 2, under the filer's name.
        (
            "schedule_d",
            ["form", "copy"],
            "Debtor 1",
            {(None, "Maria Torres"), (1, "Maria Torres")},
            [],
        ),
        ("schedule_a_b", ["form", "sheet"], "Debtor 1", {(None, "Maria Torres")}, _FILED_SHEET),
    ],
    ids=["form", "with a copy", "with a sheet"],
)
def test_a_filed_form_downloads_exactly_what_was_filed(
    api_client_authed,
    generated_form_factory,
    schedule_d_with_copies,
    schedule_a_b_with_sheet,
    affairs_rows,
    form_type,
    parts,
    box,
    printed,
    sheets,
):
    form = generated_form_factory(status="generated")
    form.form_type = form_type
    form.save()
    rows = affairs_rows(form.session, 6, ["Honda", "Toyota", "Subaru", "Mazda", "Volvo", "Kia"])
    regenerate = reverse("generated-forms-regenerate", kwargs={"pk": form.pk})
    mark_filed = reverse("generated-forms-mark-filed", kwargs={"pk": form.pk})
    assert api_client_authed.post(regenerate).status_code == 200
    assert api_client_authed.post(mark_filed).status_code == 200
    form.refresh_from_db()
    filed = form.field_values
    # Spec §6's parts document: a version, the form's own part, then one part per copy, then
    # one per attached sheet.
    document = json.loads(filed)
    assert (document["version"], [part["kind"] for part in document["parts"]]) == (2, parts)
    _rename_filer(form, "Marisol")  # the filer's later edits
    answer_financial_affairs(
        form.session, l6_rows=rows[:5] + rows[6:]
    )  # Schedule D would now print five rows, and no copy; A/B one sheet row

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    drawn = read_drawn(form_type, response.content, document["parts"])
    assert {(w.copy, w.value) for w in drawn if w.full_name == box} == printed
    spec = load_schema("schedule_a_b").groups["ab_line_3"].sheet
    assert [(page.header[0], page.rows) for page in read_sheets(response.content, spec)] == sheets
    form.refresh_from_db()
    assert (form.status, form.field_values) == ("filed", filed)


def _words(pdf):
    """Each page's words with their boxes, as MuPDF reads them."""
    return [page.get_text("words") for page in pymupdf.open("pdf", pdf)]


def _ab_group(change):
    """Change the synthetic Schedule A/B group's declaration."""
    return lambda d: change(d["groups"]["ab_line_3"])


def _rename_the_group(d):
    d["groups"]["ab_vehicles"] = d["groups"].pop("ab_line_3")
    for f in d["fields"]:
        if f["repeat"] == "ab_line_3":
            f["repeat"] = "ab_vehicles"


def _add_a_column(d):
    columns = d["groups"]["ab_line_3"]["sheet"]["columns"]
    columns[0]["width"] = 200
    columns.insert(1, {"label": "Model", "binding": "affairs.l6_rows[].name", "width": 100})


def _relabel(sheet):
    sheet["title"] = "Schedule A/B (renamed)"
    sheet["columns"][0]["label"] = "Model"


@pytest.mark.slow
@pytest.mark.parametrize(
    "edit",
    [
        _rename_the_group,
        _add_a_column,
        _ab_group(lambda g: g["sheet"]["columns"][0].update(width=29)),
        _ab_group(lambda g: _relabel(g["sheet"])),
    ],
    ids=["rename the group", "add a column", "narrow a column", "relabel"],
)
def test_a_filed_sheet_prints_what_was_filed_whatever_its_schema_says_later(
    api_client_authed, generated_form_factory, schedule_a_b_with_sheet, affairs_rows, edit
):
    # A sheet part stores the title and columns it was drawn with (R63), so a schema edit
    # that passes startup changes nothing a filed form prints (spec §6, DIG-155).
    form = generated_form_factory(status="generated")
    form.form_type = "schedule_a_b"
    form.save()
    affairs_rows(form.session, 6, ["Honda", "Toyota", "Subaru", "Mazda", "Volvo", "Kia"])
    regenerate = reverse("generated-forms-regenerate", kwargs={"pk": form.pk})
    mark_filed = reverse("generated-forms-mark-filed", kwargs={"pk": form.pk})
    assert api_client_authed.post(regenerate).status_code == 200
    assert api_client_authed.post(mark_filed).status_code == 200
    filed = _download(api_client_authed, form)
    path = schedule_a_b_with_sheet / "schedule_a_b.json"
    schema = json.loads(path.read_text())
    edit(schema)
    path.write_text(json.dumps(schema))
    load_schema.cache_clear()
    assert validate_form("schedule_a_b") == []

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    # Every word of every page, where it prints. (The bytes differ: each PDF has its own /ID.)
    assert _words(response.content) == _words(filed.content)


def test_a_form_filed_before_3a2_still_downloads(api_client_authed, generated_form_factory):
    # Filed in the shape stored before 3a2: {full name: value}, with no parts.
    form = generated_form_factory(status="filed")
    form.field_values = json.dumps({"Debtor1.First name": "Maria"})
    form.save()
    _rename_filer(form, "Marisol")

    response = _download(api_client_authed, form)

    assert _printed(response, "Debtor1.First name") == {"Maria"}
    form.refresh_from_db()
    assert form.status == "filed"


@pytest.mark.parametrize(
    "form_type,key,label",
    [
        ("form_121", "Debtor1.First name", "Debtor 1 first name"),  # fixed on a step
        ("form_103b", "3 type", "Type of assistance"),  # fixed on a step
    ],
)
def test_a_filed_form_whose_values_cannot_print_is_refused_without_a_step_or_page(
    api_client_authed, generated_form_factory, form_type, key, label
):
    # A form filed before 3a2 was stored without a check, so a self-hoster's database can
    # hold one (spec §6, §11). No step or page changes what was filed, so the refusal
    # names neither (R46).
    form = generated_form_factory(status="filed")
    form.form_type = form_type  # a filed form downloads without the packet check
    form.field_values = json.dumps(
        {"version": 2, "parts": [{"kind": "form", "values": {key: "Wąsowicz"}}]}
    )
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 422
    assert response.data == {
        "form_type": form_type,
        "error": f"The court form can't print the letter “ą” in “{label}”. "
        "Change it to a letter without the mark.",
    }


def test_a_filed_forms_stored_fixes_reach_no_refusal(api_client_authed, generated_form_factory):
    # A part's stored "fixes" name a step for a box (R8), but no step changes what was filed,
    # so the refusal still carries neither a step nor a page (R46).
    box = "Company Name 2.6"
    form = generated_form_factory(status="filed")
    form.form_type = "schedule_g"
    form.field_values = json.dumps(
        {
            "version": 2,
            "parts": [
                {"kind": "form", "values": {box: "W" * 200}, "fixes": {box: {"step": "codebtors"}}}
            ],
        }
    )
    form.save()

    response = _download(api_client_authed, form)

    assert response.status_code == 422
    # The refusal is the too-long box's own, so another 422 can't stand in for it.
    assert "is too long to fit on the court form" in response.data["error"]
    assert "step" not in response.data
    assert "page" not in response.data


def test_filed_form_without_a_snapshot_is_resolved_once_and_kept(
    api_client_authed, generated_form_factory
):
    form = generated_form_factory(status="filed")  # filed before snapshots existed

    response = _download(api_client_authed, form)

    assert _printed(response, "Debtor1.First name") == {"Maria"}
    form.refresh_from_db()
    (part,) = json.loads(form.field_values)["parts"]
    assert part["values"]["Debtor1.First name"] == "Maria"


def test_marking_a_form_filed_during_its_download_keeps_it_filed(
    api_client_authed, generated_form_factory
):
    # Drawing can take seconds, and Mark as Filed can be pressed meanwhile. The form keeps
    # the values it was filed with, so a later Generate All can't replace them (DIG-155).
    form = generated_form_factory(status="generated")
    regenerate = reverse("generated-forms-regenerate", kwargs={"pk": form.pk})
    mark_filed = reverse("generated-forms-mark-filed", kwargs={"pk": form.pk})
    assert api_client_authed.post(regenerate).status_code == 200
    form.refresh_from_db()
    filed = form.field_values
    _rename_filer(form, "Marisol")  # so the download draws values other than the stored ones
    draw = PDFFormFiller.fill
    marked = []

    def draw_then_mark_filed(filler, form_type, values):
        pdf = draw(filler, form_type, values)
        marked.append(api_client_authed.post(mark_filed).status_code)
        return pdf

    with patch.object(PDFFormFiller, "fill", draw_then_mark_filed):
        response = _download(api_client_authed, form)

    assert (response.status_code, marked) == (200, [200])
    form.refresh_from_db()
    assert (form.status, form.field_values) == ("filed", filed)


def test_a_letter_the_form_cannot_print_refuses_the_download(
    api_client_authed, generated_form_factory, caplog
):
    # An invented surname: ą is outside the court form's font, which would print "?".
    form = generated_form_factory(status="generated")
    _rename_filer(form, "Wąsowicz")

    with caplog.at_level(logging.DEBUG):
        response = _download(api_client_authed, form)

    assert response.status_code == 422
    assert response.data == {
        "form_type": "form_121",
        "error": "The court form can't print the letter “ą” in “Debtor 1 first name”. "
        "Change it to a letter without the mark.",
        "step": "debtor_info",
    }
    assert "ą" not in caplog.text  # the letter, and so the name that holds it
    assert "Debtor 1 first name" not in caplog.text


@pytest.mark.parametrize("endpoint", ["generate", "download"])
def test_form_no_longer_in_the_packet_is_refused(
    endpoint, api_client_authed, generated_form_factory
):
    form = generated_form_factory(status="generated")
    form.form_type = "form_103b"  # line 8 is pay in full for this session
    form.save()

    response = _prepare(endpoint, api_client_authed, form)

    assert response.status_code == 422
    assert response.data == {
        "form_type": "form_103b",
        "error": "This form isn't part of your packet, based on the answers you've given.",
    }


@pytest.mark.parametrize("endpoint", ["generate", "download"])
def test_missing_data_is_a_422_with_its_reason(endpoint, api_client_authed, generated_form_factory):
    form = generated_form_factory(status="generated")
    form.session.debtor_info.delete()

    response = _prepare(endpoint, api_client_authed, form)

    assert response.status_code == 422
    assert "name and address" in response.data["error"]
    form.refresh_from_db()
    assert not form.field_values  # nothing was filled in blank and stored


def test_rows_past_the_slots_download_on_a_copy(
    api_client_authed, generated_form_factory, schedule_d_with_copies, affairs_rows
):
    form = generated_form_factory(status="generated")
    form.form_type = "schedule_d"
    form.save()
    rows = affairs_rows(form.session, 6)

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    form.refresh_from_db()
    parts = json.loads(form.field_values)["parts"]
    assert [part["kind"] for part in parts] == ["form", "copy"]
    # Page 2's first slot holds the third row; its copy holds the sixth.
    drawn = read_drawn("schedule_d", response.content, parts)
    assert {(w.copy, w.value) for w in drawn if w.full_name == "Creditors Name_3"} == {
        (None, rows[2]["name"]),
        (1, rows[5]["name"]),
    }


@pytest.mark.slow
@pytest.mark.parametrize(
    "count, entries",
    [
        (6, ["2.3", "2.4", "2.5", "2.6", "", ""]),
        (8, ["2.3", "2.4", "2.5", "2.6", "2.7", "2.8"]),
    ],
    ids=["one row on the copy", "a full copy"],
)
def test_a_page_of_guarded_slots_still_takes_its_rows_on_a_copy(
    api_client_authed,
    generated_form_factory,
    schedule_d_with_copies,
    affairs_rows,
    count,
    entries,
):
    # UPL guard: page 2's boxes print only an asked answer, so they print nothing here. The
    # guard decides which boxes print, never which slots exist: rows past the last slot
    # still go to the copy's slots, numbered, as rows 3 to 5 do on page 2.
    path = schedule_d_with_copies / "schedule_d.json"
    data = json.loads(path.read_text())
    for f in data["fields"]:
        if f["repeat"] == "d_part_1" and f["page"] == 2:
            f.update(source="derived", rule="full_name", legal_review=True)
    path.write_text(json.dumps(data))
    load_schema.cache_clear()
    form = generated_form_factory(status="generated")
    form.form_type = "schedule_d"
    form.save()
    rows = affairs_rows(form.session, count)

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    form.refresh_from_db()
    parts = json.loads(form.field_values)["parts"]
    drawn = read_drawn("schedule_d", response.content, parts)
    assert [w.value for w in drawn if w.full_name in ("undefined_12", "undefined_19")] == entries
    text = "".join(page.get_text() for page in pymupdf.open("pdf", response.content))
    assert rows[0]["name"] in text  # page 1's boxes aren't guarded
    guarded = {r["name"] for r in rows[2:]} | {r["paid"] for r in rows[2:]}
    assert [value for value in guarded if value in text] == []


def test_a_template_with_no_form_is_explained_in_plain_words(
    api_client_authed, generated_form_factory
):
    # Only drawing raises TemplateHasNoForm, so since 3a2 only Download can meet one.
    form = generated_form_factory(status="generated")
    with patch.object(PDFFormFiller, "fill", side_effect=TemplateHasNoForm("form_121")):
        response = _download(api_client_authed, form)
    assert response.status_code == 422
    assert response.data == {
        "form_type": "form_121",
        "error": "This form's blank court template can't be filled in right now.",
    }


@pytest.mark.parametrize("endpoint", ["generate", "download"])
def test_unexpected_failure_logs_only_its_type(
    endpoint, api_client_authed, generated_form_factory, caplog
):
    form = generated_form_factory(status="generated")
    with patch("apps.forms.views.build_parts", side_effect=ValueError("900-11-0001")):
        response = _prepare(endpoint, api_client_authed, form)
    assert response.status_code == 500
    assert "900-11-0001" not in json.dumps(response.data)
    assert "900-11-0001" not in caplog.text
    assert "ValueError" in caplog.text
