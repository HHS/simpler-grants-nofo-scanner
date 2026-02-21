import pytest

from nofo_scanner.markdown_utils import normalize_noise_tokens


@pytest.mark.parametrize(
    "value,expected",
    [
        # Email (basic)
        ("Contact: kdews@hrsa.gov", "Contact:  email "),
        # Email (case-insensitive + punctuation)
        ("Email: Kenneth.Coriz@IHS.GOV.", "Email:  email ."),
        # URL (http/https)
        ("See https://example.com/path?q=1", "See  url "),
        ("See http://example.com", "See  url "),
        # URL (www)
        ("See www.example.com/path", "See  url "),
        # Phone numbers (common formats)
        ("Call 301-443-0655", "Call  phone "),
        ("Call (301) 443-0655", "Call  phone "),
        ("Call 301 443 0655", "Call  phone "),
        ("Call +1 301-443-0655", "Call  phone "),
        ("Call +1 (301) 443-0655", "Call  phone "),
        # CFR citations (basic)
        ("Use 45 CFR 170, Subpart B, if applicable.", "Use  citation ."),
        # CFR citation without trailing period in the citation itself
        ("See 21 CFR Part 11 for details", "See  citation "),
        # Multiple replacements in one string
        (
            "Email kdews@hrsa.gov or visit https://hrsa.gov. Call 301-443-0655.",
            "Email  email  or visit  url  Call  phone .",
        ),
        # No changes when nothing matches
        ("Nothing to replace here.", "Nothing to replace here."),
    ],
)
def test_normalize_noise_tokens(value, expected):
    assert normalize_noise_tokens(value) == expected


def test_normalize_noise_tokens_multiple_emails():
    value = "A a@b.com B c.d+e@foo-bar.org"
    out = normalize_noise_tokens(value)
    assert out.count(" email ") == 2


def test_normalize_noise_tokens_does_not_replace_non_urls():
    # "www" without a dot should not match the URL regex
    value = "This is www not a url"
    assert normalize_noise_tokens(value) == value


def test_normalize_noise_tokens_does_not_replace_partial_email():
    # Missing TLD; should not match
    value = "Contact: someone@localhost"
    assert normalize_noise_tokens(value) == value


def test_normalize_noise_tokens_cfr_stops_at_period():
    # CFR_RE is [^.]*, so it should stop at the first period
    value = "See 45 CFR 170, Subpart B. Next sentence."
    out = normalize_noise_tokens(value)
    assert out == "See  citation . Next sentence."
