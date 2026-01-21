# import pytest

from nofo_scanner.prompts import (
    DEFAULT_PROMPT_KEY,
    PRESET_PROMPTS,
    build_final_prompt,
    get_prompt,
    preset_prompts_as_json,
)


def test_preset_prompts_as_json_shape():
    data = preset_prompts_as_json()

    # Keys should match your preset registry
    assert set(data.keys()) == set(PRESET_PROMPTS.keys())

    # Each value should be {"label": str, "prompt": str}
    for key, payload in data.items():
        assert "label" in payload
        assert "prompt" in payload
        assert isinstance(payload["label"], str)
        assert isinstance(payload["prompt"], str)


def test_get_prompt_defaults_to_default_key_when_missing_or_unknown():
    key, text = get_prompt(None, None)
    assert key == DEFAULT_PROMPT_KEY
    assert text  # should not be empty for the default preset

    key2, text2 = get_prompt("not-a-real-key", "some hacked text")
    assert key2 == DEFAULT_PROMPT_KEY
    assert text2  # still should resolve to the default preset prompt


def test_get_prompt_strips_key_and_text():
    # Key whitespace should be ignored
    key, text = get_prompt(f"  {DEFAULT_PROMPT_KEY}  ", "   ignored   ")
    assert key == DEFAULT_PROMPT_KEY

    # For non-custom preset keys, prompt_text should be ignored (authoritative preset)
    assert text == PRESET_PROMPTS[DEFAULT_PROMPT_KEY].prompt.strip()


def test_get_prompt_preset_is_authoritative_ignores_passed_text():
    # Pick any preset with a non-empty prompt
    preset_key = "plain_language_alternatives"
    assert PRESET_PROMPTS[preset_key].prompt.strip()

    key, text = get_prompt(preset_key, "HACKED OVERRIDE TEXT")
    assert key == preset_key
    assert text == PRESET_PROMPTS[preset_key].prompt.strip()


def test_get_prompt_custom_uses_passed_text_when_preset_prompt_empty():
    # "custom" preset has empty prompt, so user text should be used
    key, text = get_prompt("custom", "  hello world  ")
    assert key == "custom"
    assert text == "hello world"


def test_get_prompt_custom_empty_returns_empty():
    key, text = get_prompt("custom", "   ")
    assert key == "custom"
    assert text == ""


def test_build_final_prompt_includes_core_sections():
    final = build_final_prompt(
        body="BODY_TEXT",
        fkscore="42.0",
        reading_level="Grade 9",
        instruction="DO THE THING",
    )

    # Don't be too strict about exact formatting; just verify important parts appear.
    assert "Flesch-Kincaid" in final
    assert "42.0" in final
    assert "Grade 9" in final
    assert "TEXT:" in final
    assert "BODY_TEXT" in final
    assert "INSTRUCTION:" in final
    assert "DO THE THING" in final
    assert "Return your answer in strict Markdown formatting" in final
