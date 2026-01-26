import pytest

from nofo_scanner.nofo_utils import extract_nofo_uuid, get_section_step_name

NOFO_UUID = "20fadec3-d557-4845-9ef9-d7a7ab28b3f8"


@pytest.mark.parametrize(
    "value",
    [
        "https://nofos.simpler.grants.gov/nofos/20fadec3-d557-4845-9ef9-d7a7ab28b3f8/edit",
        "https://nofos.simpler.grants.gov/nofos/20fadec3-d557-4845-9ef9-d7a7ab28b3f8",
        "https://nofos.simpler.grants.gov/nofos/20fadec3-d557-4845-9ef9-d7a7ab28b3f8/section/6eb0bc9b-0818-4a40-b275-4f90ee36ec43/subsection/d110546b-dd96-4bbc-bdf7-fe1e5cea4669/edit",
        "20fadec3-d557-4845-9ef9-d7a7ab28b3f8",
        "  20fadec3-d557-4845-9ef9-d7a7ab28b3f8  ",
        # URL without scheme should still work
        "nofos.simpler.grants.gov/nofos/20fadec3-d557-4845-9ef9-d7a7ab28b3f8/edit",
    ],
)
def test_extract_nofo_uuid_success(value):
    assert extract_nofo_uuid(value) == NOFO_UUID


def test_extract_nofo_uuid_rejects_uuid_not_in_nofos_position():
    # Has a UUID, but not preceded by /nofos/
    with pytest.raises(ValueError):
        extract_nofo_uuid(
            "https://nofos.simpler.grants.gov/section/6eb0bc9b-0818-4a40-b275-4f90ee36ec43"
        )


def test_extract_nofo_uuid_rejects_nofos_without_uuid():
    with pytest.raises(ValueError):
        extract_nofo_uuid("https://nofos.simpler.grants.gov/nofos/")


def test_extract_nofo_uuid_rejects_non_uuid_after_nofos():
    with pytest.raises(ValueError):
        extract_nofo_uuid("https://nofos.simpler.grants.gov/nofos/not-a-uuid/edit")


def test_extract_nofo_uuid_empty_input():
    with pytest.raises(ValueError):
        extract_nofo_uuid("")


@pytest.mark.parametrize(
    "value,expected",
    [
        ("Step 1: Review the Opportunity", "Step 1"),
        ("Step 3: Build Your Application", "Step 3"),
        ("Contacts and Support", "Contacts and Support"),
        (" Step 4: Something ", "Step 4"),
        (None, ""),
    ],
)
def test_get_section_step_name(value, expected):
    assert get_section_step_name(value) == expected
