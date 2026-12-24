import pytest

from src.ai.preprocessing import near_duplicates, normalize_text


def test_normalization_keeps_constraints_and_amounts():
    raw = "  <b>NO</b>\tpeanuts &amp; salt.\n２００ MAD; ½ kg\x00.  "
    cleaned = "no peanuts & salt. 200 mad; 1⁄2 kg."
    assert normalize_text(raw) == cleaned
    assert normalize_text(cleaned) == cleaned


@pytest.mark.parametrize("raw", ["", " \t\u200b", "<br>", "!!!", None])
def test_empty_or_nonlinguistic_text_is_invalid(raw):
    with pytest.raises(ValueError):
        normalize_text(raw)


def test_near_duplicates_find_reordered_phrases_without_merging_unrelated_text():
    records = {
        "a": "find a quick dinner with lentils and carrots",
        "b": "find a quick dinner with carrots and lentils",
        "c": "hello and welcome",
    }
    assert [(a, b) for a, b, _score in near_duplicates(records)] == [("a", "b")]


def test_format_control_inside_word_does_not_split_it():
    assert normalize_text("with\u200bout gluten") == "without gluten"
