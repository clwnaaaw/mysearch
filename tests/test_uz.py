import json

import pytest

from mysearch import Index, tokenize, tokenize_uz
from mysearch.cli import main


def term(word):
    return tokenize_uz(word)[0][0]


@pytest.mark.parametrize(
    "latin, cyrillic",
    [
        ("salom", "салом"),
        ("o'zbek", "ўзбек"),
        ("tog'", "тоғ"),
        ("yer", "ер"),
        ("maktab", "мактаб"),
        ("ma'no", "маъно"),
        ("sirk", "цирк"),
        ("funksiya", "функция"),
        ("shahar", "шаҳар"),
    ],
)
def test_both_scripts_give_one_term(latin, cyrillic):
    assert term(latin) == term(cyrillic)


@pytest.mark.parametrize("apostrophe", ["'", "`", "\u2018", "\u2019", "\u02bb", "\u02bc"])
def test_every_apostrophe_style_is_the_same(apostrophe):
    assert tokenize(f"o{apostrophe}zbek") == [("o'zbek", 0)]


def test_cross_script_search_survives_save_and_load(tmp_path):
    index = Index(tokenizer=tokenize_uz)
    index.add_document("a", "x " * 80 + "Салом дунё")
    index.save(tmp_path / "i.json")
    hit = Index.load(tmp_path / "i.json").search("salom")[0]
    assert hit.path == "a"
    assert "Салом" in hit.snippet


def test_cli_uz_flag(tmp_path, capsys):
    (tmp_path / "a.md").write_text("Салом дунё", encoding="utf-8")
    index_file = str(tmp_path / "i.json")
    main(["index", str(tmp_path), "--uz", "--index", index_file])
    main(["query", "salom", "--index", index_file])
    assert "a.md" in capsys.readouterr().out


def test_snippet_matches_whole_words_only():
    index = Index()
    index.add_document("a", "We start early. " + "x " * 80 + "Modern art museum.")
    assert "art museum" in index.search("art")[0].snippet


def test_damaged_index_is_a_value_error(tmp_path):
    (tmp_path / "i.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
    with pytest.raises(ValueError):
        Index.load(tmp_path / "i.json")


def test_unwritable_index_path_fails_clearly(tmp_path, capsys):
    target = str(tmp_path / "no" / "dir" / "i.json")
    assert main(["index", str(tmp_path), "--index", target]) == 2
    assert "error:" in capsys.readouterr().err


def test_top_must_be_positive():
    with pytest.raises(SystemExit):
        main(["query", "x", "--top", "0"])
