from mysearch.tokenizer import tokenize


def terms(text):
    return [term for term, _ in tokenize(text)]


def test_lowercases_and_drops_filler_words():
    assert terms("Python is great for Data") == ["python", "great", "data"]


def test_positions_count_dropped_words():
    assert tokenize("state of the art") == [("state", 0), ("art", 3)]


def test_punctuation_is_ignored():
    assert terms("Hello, world! (again)") == ["hello", "world", "again"]


def test_keeps_apostrophes_inside_words():
    assert terms("O'zbek tili") == ["o'zbek", "tili"]
    assert terms("don't stop") == ["don't", "stop"]


def test_works_with_cyrillic():
    assert terms("Салом, Олам!") == ["салом", "олам"]


def test_numbers_are_tokens():
    assert terms("version 3 released in 2026") == ["version", "3", "released", "2026"]


def test_empty_text():
    assert tokenize("") == []
    assert tokenize("   ...   ") == []
