from lecture.glossary import apply_glossary, glossary_hotwords, normalise_tokens


def test_glossary_rewrites_only_explicit_aliases_and_preserves_word_time(tmp_path):
    glossary = tmp_path / "glossary.yaml"
    glossary.write_text(
        "terms:\n"
        "  - canonical: jump cut\n"
        "    aliases: [jampcut]\n"
        "  - canonical: B-roll\n"
        "    aliases: [b roll, broll]\n",
        encoding="utf-8",
    )
    words = [
        {"w": " A ", "s": 0.0, "e": 0.2, "p": 0.9},
        {"w": "jampcut", "s": 0.2, "e": 0.7, "p": 0.6},
        {"w": " and ", "s": 0.7, "e": 0.9, "p": 0.9},
        {"w": "B", "s": 0.9, "e": 1.0, "p": 0.9},
        {"w": " roll.", "s": 1.0, "e": 1.3, "p": 0.8},
    ]

    fixed = apply_glossary(words, glossary)

    assert "".join(row["w"] for row in fixed) == " A jump cut and B-roll."
    assert fixed[1]["s"] == 0.2 and fixed[1]["e"] == 0.7
    assert fixed[-1]["e"] == 1.3


def test_glossary_hotwords_include_user_terms_and_script_terms(tmp_path):
    glossary = tmp_path / "glossary.yaml"
    glossary.write_text(
        "terms:\n"
        "  - canonical: source footage\n"
        "    aliases: []\n"
        "  - canonical: B-roll\n"
        "    aliases: []\n",
        encoding="utf-8",
    )

    hotwords = glossary_hotwords("SELECT, WHERE", "We review source footage today.", glossary)

    assert "SELECT" in hotwords
    assert "WHERE" in hotwords
    assert "source footage" in hotwords
    assert "B-roll" not in hotwords


def test_glossary_normalisation_ignores_case_accents_and_punctuation():
    assert normalise_tokens("B-Roll, JumpCut!") == ["b", "roll", "jumpcut"]
