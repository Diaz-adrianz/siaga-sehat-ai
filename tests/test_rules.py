from src.redflags import find_red_flags


def test_cue_matches():
    assert find_red_flags("saya sesak napas sejak malam") == ["sesak napas"]


def test_negated_cue_still_fires():
    assert find_red_flags("tidak ada sesak napas") != []


def test_no_cue_returns_empty():
    assert find_red_flags("gatal di tangan sejak 3 hari") == []
