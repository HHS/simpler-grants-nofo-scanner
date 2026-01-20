from __future__ import annotations

from dataclasses import dataclass

DEFAULT_PROMPT_KEY = "analyze_complexity"
MAX_CUSTOM_PROMPT_CHAR_LENGTH = 1000


@dataclass(frozen=True)
class PromptOption:
    key: str
    label: str
    prompt: str


PRESET_PROMPTS: dict[str, PromptOption] = {
    "analyze_complexity": PromptOption(
        key="analyze_complexity",
        label="Analyze what makes this section complex",
        prompt=(
            "Analyze why this specific text has the reading level that it does. "
            "Point out areas where the text fails to meet the Digital.gov Principles of plain language. "
            "Respond in 250 words or less."
        ),
    ),
    "plain_language_alternatives": PromptOption(
        key="plain_language_alternatives",
        label="Suggest plain language alternatives for this section",
        prompt=(
            "Suggest simpler alternative phrases for this text. "
            "Use a before/after table for simple side-by-side comparison. "
            "One table per change, please, with a concise explanation of the improvent below each table. "
            "Summarize key changes at the end with 2-3 explanatory bullet points describing significant changes. "
            "Respond in 450 words or less."
        ),
    ),
    "custom": PromptOption(
        key="custom",
        label="Enter a custom prompt",
        prompt="",
    ),
}


def preset_prompts_as_json() -> dict[str, dict[str, str]]:
    """
    Template-friendly structure: dict[str, {label,prompt}]
    (because dataclasses aren’t JSON-serializable by default)
    """
    return {
        k: {"label": v.label, "prompt": v.prompt} for k, v in PRESET_PROMPTS.items()
    }


def get_prompt(prompt_key: str | None, prompt_text: str | None) -> tuple[str, str]:
    """
    Returns (resolved_key, resolved_prompt_text).

    Rules:
    - Unknown/empty keys fall back to DEFAULT_PROMPT_KEY.
    - If the preset prompt is non-empty, it is authoritative (ignore prompt_text).
    - If the preset prompt is empty, accept prompt_text.
    """
    key = (prompt_key or "").strip() or DEFAULT_PROMPT_KEY
    option = PRESET_PROMPTS.get(key) or PRESET_PROMPTS[DEFAULT_PROMPT_KEY]
    key = option.key

    # Authoritative preset
    if option.prompt.strip():
        return key, option.prompt.strip()

    # If "custom" there won't be an option.prompt so we use passed-in text
    text = (prompt_text or "").strip()
    return key, text


def build_final_prompt(
    *, body: str, fkscore: str, reading_level: str, instruction: str
) -> str:
    """
    Renders the server-side wrapper prompt you described.
    """
    return f"""
Here is a segment of text that has a Flesch-Kincaid score of {fkscore}
with a reading level of {reading_level}.

This text is for a Notice of Opportunity document that will be posted on Grants.gov.

TEXT:
{body}

INSTRUCTION:
{instruction}

Return your answer in Markdown: use headings (no h1s or h2s) and bullet points.
""".strip()
