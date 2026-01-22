import pytest

from nofo_scanner.nofo_schema import validate_nofo_minimal


def make_valid_payload(overrides=None):
    payload = {
        "title": "Example NOFO",
        "number": "RFA-JG-26-034",
        "sections": [
            {
                "name": "Section 1",
                "subsections": [{"name": "Sub 1", "body": "Hello"}],
            }
        ],
    }
    if overrides:
        payload.update(overrides)
    return payload


def test_valid_payload_returns_none():
    assert validate_nofo_minimal(make_valid_payload()) is None


@pytest.mark.parametrize("payload", [None, "nope", 123, [], object()])
def test_root_must_be_object(payload):
    assert validate_nofo_minimal(payload) == "Root must be an object."


@pytest.mark.parametrize(
    "missing_key",
    ["title", "number", "sections"],
)
def test_missing_required_fields(missing_key):
    payload = make_valid_payload()
    payload.pop(missing_key)
    assert validate_nofo_minimal(payload) == f"Missing required field: {missing_key}"


@pytest.mark.parametrize("sections_value", [None, "", {}, "abc", 123])
def test_sections_must_be_array(sections_value):
    payload = make_valid_payload({"sections": sections_value})
    assert validate_nofo_minimal(payload) == "sections must be an array."


def test_sections_item_must_be_object():
    payload = make_valid_payload({"sections": ["not-an-object"]})
    assert validate_nofo_minimal(payload) == "sections[0] must be an object."


def test_section_missing_name():
    payload = make_valid_payload({"sections": [{"subsections": []}]})
    assert validate_nofo_minimal(payload) == "sections[0] missing name."


@pytest.mark.parametrize("bad_subsections", [None, "", {}, 123, "abc"])
def test_subsections_must_be_array_if_present(bad_subsections):
    payload = make_valid_payload(
        {"sections": [{"name": "Section 1", "subsections": bad_subsections}]}
    )
    assert validate_nofo_minimal(payload) == "sections[0].subsections must be an array."


def test_subsections_can_be_omitted_entirely():
    payload = make_valid_payload({"sections": [{"name": "Section 1"}]})
    assert validate_nofo_minimal(payload) is None


def test_only_first_error_is_returned():
    # Missing title should be detected before sections type issues
    payload = make_valid_payload({"sections": "not a list"})
    payload.pop("title")
    assert validate_nofo_minimal(payload) == "Missing required field: title"
