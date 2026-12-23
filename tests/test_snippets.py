from mysearch.snippets import make_snippet


def test_snippet_contains_the_match():
    text = "Intro text. " * 20 + "A binary search tree keeps keys sorted. " + "End. " * 20
    snippet = make_snippet(text, ["binary search tree"])
    assert "binary search tree" in snippet
    assert snippet.startswith("...")
    assert snippet.endswith("...")


def test_match_is_case_insensitive():
    assert "Python" in make_snippet("I love Python a lot", ["python"])


def test_short_text_has_no_ellipsis():
    assert make_snippet("tiny text", ["tiny"]) == "tiny text"


def test_falls_back_to_start_of_text_when_nothing_matches():
    snippet = make_snippet("alpha beta gamma", ["zzz"], width=5)
    assert snippet == "alpha..."


def test_whitespace_is_collapsed():
    assert make_snippet("one\n\n two\tthree", ["two"]) == "one two three"


def test_empty_text():
    assert make_snippet("", ["x"]) == ""
    assert make_snippet("   \n ", ["x"]) == ""
