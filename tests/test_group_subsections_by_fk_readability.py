from nofo_scanner.nofo_utils import group_subsections_by_fk_readability


def test_groups_subsections_into_correct_fk_buckets(monkeypatch):
    # --- stub markdown_to_plaintext (identity function) ---
    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.markdown_to_plaintext",
        lambda text: text,
    )

    # --- stub fkscore ---
    class FakeFKScore:
        def __init__(self, readability):
            self.score = {"readability": readability}

    def fake_fkscore(text):
        scores = {
            "professional": 5,
            "graduate": 20,
            "college": 40,
            "high": 65,
        }
        return FakeFKScore(scores[text])

    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.fkscore",
        fake_fkscore,
    )

    nofo = {
        "sections": [
            {
                "name": "Eligibility",
                "subsections": [
                    {
                        "name": "Prof",
                        "order": 1,
                        "html_id": "s1",
                        "body": "professional",
                    },
                    {
                        "name": "Grad",
                        "order": 2,
                        "html_id": "s2",
                        "body": "graduate",
                    },
                    {
                        "name": "College",
                        "order": 3,
                        "html_id": "s3",
                        "body": "college",
                    },
                    {
                        "name": "HS",
                        "order": 4,
                        "html_id": "s4",
                        "body": "high",
                    },
                ],
            }
        ]
    }

    groups = group_subsections_by_fk_readability(nofo)

    assert len(groups) == 4

    assert len(groups[0]["subsections"]) == 1  # professional
    assert len(groups[1]["subsections"]) == 1  # graduate
    assert len(groups[2]["subsections"]) == 1  # college
    assert len(groups[3]["subsections"]) == 1  # high school


def test_subsections_without_body_are_skipped(monkeypatch):
    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.markdown_to_plaintext",
        lambda text: text,
    )

    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.fkscore",
        lambda text: type("FK", (), {"score": {"readability": 20}})(),
    )

    nofo = {
        "sections": [
            {
                "name": "Test",
                "subsections": [
                    {
                        "name": "No body",
                        "order": 1,
                        "html_id": "s1",
                        "body": None,
                    }
                ],
            }
        ]
    }

    groups = group_subsections_by_fk_readability(nofo)

    assert all(len(group["subsections"]) == 0 for group in groups)


def test_falls_back_to_order_when_name_missing(monkeypatch):
    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.markdown_to_plaintext",
        lambda text: text,
    )

    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.fkscore",
        lambda text: type("FK", (), {"score": {"readability": 5}})(),
    )

    nofo = {
        "sections": [
            {
                "name": "Test section",
                "subsections": [
                    {
                        "name": "",
                        "order": 7,
                        "html_id": "abc",
                        "body": "hard",
                    }
                ],
            }
        ]
    }

    groups = group_subsections_by_fk_readability(nofo)

    item = groups[0]["subsections"][0]  # professional
    assert item["name"] == "(#7)"


def test_subsections_sorted_by_readability(monkeypatch):
    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.markdown_to_plaintext",
        lambda text: text,
    )

    def fake_fkscore(text):
        return type(
            "FK",
            (),
            {"score": {"readability": int(text)}},
        )()

    monkeypatch.setattr(
        "nofo_scanner.nofo_utils.fkscore",
        fake_fkscore,
    )

    nofo = {
        "sections": [
            {
                "name": "Sorting",
                "subsections": [
                    {"name": "A", "order": 1, "html_id": "a", "body": "30"},
                    {"name": "B", "order": 2, "html_id": "b", "body": "10"},
                    {"name": "C", "order": 3, "html_id": "c", "body": "20"},
                ],
            }
        ]
    }

    groups = group_subsections_by_fk_readability(nofo)

    graduate = groups[1]["subsections"]  # 10–29 bucket
    scores = [item["readability"] for item in graduate]

    assert scores == [10, 20]
