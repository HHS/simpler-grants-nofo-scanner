import pytest

from nofo_scanner.nofo_utils import normalize_nofo


def test_sections_sorted_by_order_with_missing_as_zero():
    nofo = {
        "sections": [
            {"name": "B", "order": 2},
            {"name": "A"},  # missing order → 0
            {"name": "C", "order": 3},
        ]
    }

    normalized = normalize_nofo(nofo)

    names = [s["name"] for s in normalized["sections"]]
    assert names == ["A", "B", "C"]


def test_subsections_sorted_by_order_with_missing_as_zero():
    nofo = {
        "sections": [
            {
                "name": "Section",
                "subsections": [
                    {"name": "B", "order": 2},
                    {"name": "A"},  # missing order → 0
                    {"name": "C", "order": 3},
                ],
            }
        ]
    }

    normalized = normalize_nofo(nofo)

    subsection_names = [ss["name"] for ss in normalized["sections"][0]["subsections"]]
    assert subsection_names == ["A", "B", "C"]


def test_original_nofo_is_not_mutated():
    nofo = {
        "sections": [
            {"name": "B", "order": 2},
            {"name": "A", "order": 1},
        ]
    }

    original_sections = list(nofo["sections"])

    _ = normalize_nofo(nofo)

    # Original order should be unchanged
    assert nofo["sections"] == original_sections


def test_returns_new_nofo_object():
    nofo = {"sections": []}

    normalized = normalize_nofo(nofo)

    assert normalized is not nofo


def test_sections_and_subsections_are_copied():
    nofo = {
        "sections": [
            {
                "name": "Section",
                "order": 1,
                "subsections": [
                    {"name": "Sub", "order": 1},
                ],
            }
        ]
    }

    normalized = normalize_nofo(nofo)

    # Section dict is copied
    assert normalized["sections"][0] is not nofo["sections"][0]

    # Subsection dict is copied
    assert (
        normalized["sections"][0]["subsections"][0]
        is not nofo["sections"][0]["subsections"][0]
    )


def test_handles_missing_sections_and_subsections():
    nofo = {}

    normalized = normalize_nofo(nofo)

    assert normalized["sections"] == []


# --- Drop "Basic information" tests -------------------------------


def test_removes_basic_information_subsection_when_first():
    nofo = {
        "sections": [
            {
                "name": "Overview",
                "subsections": [
                    {"name": "Basic information", "order": 1},
                    {"name": "Eligibility", "order": 2},
                ],
            }
        ]
    }

    normalized = normalize_nofo(nofo)

    subsections = normalized["sections"][0]["subsections"]
    names = [ss["name"] for ss in subsections]

    assert names == ["Eligibility"]


def test_basic_information_match_is_case_insensitive():
    nofo = {
        "sections": [
            {
                "subsections": [
                    {"name": "BASIC INFORMATION"},
                    {"name": "Details"},
                ]
            }
        ]
    }

    normalized = normalize_nofo(nofo)

    names = [ss["name"] for ss in normalized["sections"][0]["subsections"]]
    assert names == ["Details"]


def test_does_not_remove_basic_information_if_not_first():
    nofo = {
        "sections": [
            {
                "subsections": [
                    {"name": "Intro"},
                    {"name": "Basic information"},
                ]
            }
        ]
    }

    normalized = normalize_nofo(nofo)

    names = [ss["name"] for ss in normalized["sections"][0]["subsections"]]
    assert names == ["Intro", "Basic information"]


def test_does_not_remove_basic_information_in_later_sections():
    nofo = {
        "sections": [
            {"subsections": [{"name": "Intro"}]},
            {"subsections": [{"name": "Basic information"}]},
        ]
    }

    normalized = normalize_nofo(nofo)

    assert normalized["sections"][1]["subsections"][0]["name"] == "Basic information"
