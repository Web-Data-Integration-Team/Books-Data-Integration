from book_normalization import normalize_main_title, normalize_publication_year
from publisher_normalization import normalize_publisher, pub_jaccard, pub_tokens


def test_main_title_removes_known_trailing_additions_but_keeps_other_colons():
    assert normalize_main_title("A Title (novel)") == "A Title"
    assert normalize_main_title("A Title (movie tie-in)") == "A Title"
    assert normalize_main_title("A Title (Part 2): The Sequel") == "A Title (Part 2): The Sequel"
    assert normalize_main_title("A Title: A Novel") == "A Title"
    assert normalize_main_title("A Title: A Memoir (series note)") == "A Title"
    assert normalize_main_title("The Lost Fleet: Dauntless") == "The Lost Fleet: Dauntless"


def test_dbpedia_secondary_title_cleanup_is_source_scoped():
    value = "Death in Paradise (novel)  Death in Paradise  1"
    assert normalize_main_title(value, source="dbpedia") == "Death in Paradise"
    assert normalize_main_title(value, source="amazon") == value


def test_publication_year_preserves_missing_and_rejects_unrecognized_values():
    assert normalize_publication_year("2003") == "2003"
    assert normalize_publication_year("2003-05-14") == "2003"
    assert normalize_publication_year("May 14, 2003") == "2003"
    assert normalize_publication_year("05/14/2003") == "2003"
    assert normalize_publication_year("0779-03-21") == "0779"
    assert normalize_publication_year("2003-19-44") is None
    assert normalize_publication_year("unknown") is None
    assert normalize_publication_year(None) is None


def test_publisher_normalization_uses_minji_stopwords_parentheticals_and_fallback():
    assert normalize_publisher("Hill and Wang") == normalize_publisher("Hill & Wang")
    assert normalize_publisher("Penguin Books") == "penguin"
    assert normalize_publisher("Penguin Press") == "penguin"
    assert normalize_publisher("Penguin Group") == "penguin"
    assert normalize_publisher("Penguin Sons") == "penguin"
    assert normalize_publisher("Penguin (USA)") == "penguin"
    assert normalize_publisher("Penguin (New York)") == "penguin"
    assert normalize_publisher("Penguin (UK) Books") == "penguin"
    # Minji's fallback retains all original normalized tokens if the stop list removes every token.
    assert normalize_publisher("The Book Group") == "book group the"
    # Apostrophes are deleted without a special possessive-s rule.
    assert normalize_publisher("Putnam's Sons") == "putnams"
    assert normalize_publisher("Putnam Sons") == "putnam"
    assert normalize_publisher("St. Martin's") == "martins st"
    assert pub_tokens(None) == set()
    assert normalize_publisher(None) == ""
    assert pub_jaccard(None, None) == 0.0
    assert pub_jaccard("Penguin Books", "Penguin Press") == 1.0


def test_empty_publishers_never_compare_as_a_match():
    assert pub_jaccard("", "") == 0.0
    assert pub_jaccard("   ", None) == 0.0
    assert pub_jaccard(None, "Penguin Press") == 0.0
