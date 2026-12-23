from mysearch.bm25 import idf, term_score


def test_rarer_words_have_higher_idf():
    assert idf(10, 1) > idf(10, 5) > idf(10, 10)


def test_idf_is_never_negative():
    assert idf(10, 10) > 0
    assert idf(1, 1) > 0


def test_zero_frequency_scores_zero():
    assert term_score(0, 10, 10.0, 1.0) == 0.0


def test_repeating_a_word_helps_with_diminishing_returns():
    one = term_score(1, 10, 10.0, 1.0)
    two = term_score(2, 10, 10.0, 1.0)
    ten = term_score(10, 10, 10.0, 1.0)
    assert one < two < ten
    assert two < 2 * one
    assert ten < 10 * one


def test_longer_documents_score_lower():
    short = term_score(1, 5, 10.0, 1.0)
    long = term_score(1, 50, 10.0, 1.0)
    assert short > long


def test_b_zero_ignores_length():
    short = term_score(1, 5, 10.0, 1.0, b=0.0)
    long = term_score(1, 50, 10.0, 1.0, b=0.0)
    assert short == long


def test_handles_empty_collection():
    assert term_score(1, 0, 0.0, 1.0) > 0
