"""Tests for the form-schema loader and validator."""

import json

import pytest

from apps.forms.registry import get_all_form_types
from apps.forms.schema import FieldSpec, FormSchema, load_schema

SAMPLE = {
    "form_type": "form_test",
    "template_filename": "b_107_0425-form.pdf",
    "template_version": "abc123",
    "fields": [
        {
            "pdf_field": "Debtor 1",
            "type": "text",
            "source": "derived",
            "page": 1,
            "label": "Debtor name",
            "required": True,
            "conditional_on": None,
            "value": None,
            "rule": "full_name",
            "ingest_key": None,
            "binding": None,
            "repeat": None,
            "repeat_capacity": None,
            "row": None,
            "legal_review": False,
        }
    ],
}


def test_load_schema_returns_dataclass(tmp_path, settings):
    settings.FORM_SCHEMAS_DIRECTORY = tmp_path
    (tmp_path / "form_test.json").write_text(json.dumps(SAMPLE))

    schema = load_schema("form_test")

    assert isinstance(schema, FormSchema)
    assert schema.template_version == "abc123"
    assert len(schema.fields) == 1
    assert isinstance(schema.fields[0], FieldSpec)
    assert schema.fields[0].rule == "full_name"


def test_load_schema_missing_file_raises(tmp_path, settings):
    settings.FORM_SCHEMAS_DIRECTORY = tmp_path
    with pytest.raises(FileNotFoundError):
        load_schema("does_not_exist")


def test_a_schema_field_with_a_ui_block_is_refused_at_load(tmp_path, settings):
    settings.FORM_SCHEMAS_DIRECTORY = tmp_path
    schema_data = {
        "form_type": "test_form",
        "template_filename": "test.pdf",
        "template_version": "v1",
        "fields": [
            {
                "pdf_field": "street",
                "type": "text",
                "source": "asked",
                "page": 1,
                "label": "Street",
                "required": True,
                "conditional_on": None,
                "value": None,
                "rule": None,
                "ingest_key": None,
                "binding": "petition.venue_choice",
                "repeat": None,
                "repeat_capacity": None,
                "row": None,
                "legal_review": False,
                "ui": {
                    "step": "Address",
                    "prompt": "What is your street address?",
                    "widget": "text",
                    "help_text": "No PO Boxes",
                },
            }
        ],
    }
    (tmp_path / "test_form.json").write_text(json.dumps(schema_data))

    with pytest.raises(TypeError, match="unexpected keyword argument 'ui'"):
        load_schema("test_form")


@pytest.mark.parametrize("form_type", get_all_form_types())
def test_a_forms_schema_loads_and_each_field_names_a_known_source(form_type):
    schema = load_schema(form_type)

    assert schema.form_type == form_type
    for f in schema.fields:
        assert f.source in (
            "presume",
            "derived",
            "constant",
            "asked",
            "ingested",
            "db_aggregate",
            "signature",
        )
