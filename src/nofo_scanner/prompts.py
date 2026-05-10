from __future__ import annotations

from dataclasses import dataclass

DEFAULT_PROMPT_KEY = "analyze_complexity"
MAX_CUSTOM_PROMPT_CHAR_LENGTH = 1200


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
            "Analyze why this specific text has the F-K reading level that it does in 1 sentence. "
            "Then highlight areas where the text fails to meet the Digital.gov Principles of plain language. "
            "Use specific examples from the text that illustrate not meeting plain-language principles. "
            "Name the principle (h4), add a brief explanation (short sentence), and then list 2-3 directly-quoted illustrative passages from the text. "
            "Your explanations should be at a 5th grade reading level. "
            "Respond in 300 words or less."
        ),
    ),
    "plain_language_alternatives": PromptOption(
        key="plain_language_alternatives",
        label="Suggest plain language alternatives for this section",
        prompt=(
            "Suggest simpler alternative phrases for this text. (h3: Suggested alternatives) "
            "Try to keep text paragraphs and lists together, rather than breaking content into very short chucks. "
            "Around 500 characters is a good-sized chunk, but longer or shorter chunks are also fine (try to follow how the original content is grouped). "
            "For longer segments of text, try to limit the number of suggestions to 7, prioritizing high-complexity segments. "
            "Use a before/after table for simple side-by-side comparison. "
            "One table per change, and 1 content row per table. "
            "Add a concise explanation (<p>) of the improvement below each table, followed by a break tag (<br>). "
            "Do not add any introductory or concluding content, just repeat: a table, a summary paragraph, and a break tag. "
            "Your explanations should be at a 5th grade reading level."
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
Here is a segment of text from a Notice of Financial Opportunity (NOFO) document that will be posted publicly on Grants.gov.

It has a Flesch-Kincaid score of {fkscore} with a reading level of {reading_level}.

TEXT:
<text>
{body}
</text>

INSTRUCTION:
<instruction>
{instruction}
</instruction>

FORMAT:
Return your answer in strict Markdown formatting. Use headings (no h1s or h2s) and bullet points. Always include an empty line before tables or lists. Use HTML (not Markdown) for formatting content _inside_ table cells.
""".strip()
