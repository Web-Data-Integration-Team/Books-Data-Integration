from publisher_normalization import normalize_publisher, pub_tokens
from publisher_voting import publisher_vote


def test_missing_publishers_do_not_form_a_vote():
    for values in (["", "   "], [None, None], [None, "", "   "]):
        value, confidence, metadata = publisher_vote(values)
        assert value is None
        assert confidence == 0.0
        assert metadata == {"reason": "no_valid_values"}


def test_generic_only_publishers_follow_minjis_fallback_instead_of_becoming_empty():
    assert normalize_publisher("Publishing Company") == "company publishing"
    assert normalize_publisher("The Publishing Company") == "company publishing the"
    value, confidence, metadata = publisher_vote(["Publishing Company", "The Publishing Company"])
    assert value == "Publishing Company"
    assert confidence == 0.5
    assert metadata["clusters"] == 2


def test_empty_normalized_key_is_excluded_when_a_valid_publisher_exists():
    value, confidence, metadata = publisher_vote(
        ["   ", "Penguin Press"],
        sources=["g1", "a1"],
        source_datasets={"g1": "goodreads", "a1": "amazon"},
    )
    assert value == "Penguin Press"
    assert confidence == 1.0
    assert metadata["normalized_key"] == normalize_publisher("Penguin Press")
    assert metadata["votes"] == 1


def test_nonempty_equivalent_publishers_vote_together_and_keep_source_spelling():
    value, confidence, metadata = publisher_vote(["Hill & Wang", "Hill and Wang"])
    assert value in {"Hill & Wang", "Hill and Wang"}
    assert confidence == 1.0
    assert metadata["votes"] == 2


def test_putnams_apostrophe_behavior_matches_minji_implementation():
    assert normalize_publisher("Putnam's Sons") == "putnams"
    assert normalize_publisher("Putnam Sons") == "putnam"
    value, confidence, metadata = publisher_vote(["Putnam's Sons", "Putnam Sons"])
    assert value == "Putnam's Sons"
    assert confidence == 0.5
    assert metadata["clusters"] == 2


def test_st_martins_apostrophe_behavior_matches_minji_implementation():
    assert normalize_publisher("St. Martin's") == "martins st"
    assert normalize_publisher("St Martins") == "martins st"
    assert "martins" in pub_tokens("St. Martin's")
