import json

import pytest

from mysearch import Index
from mysearch.tokenizer import tokenize


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "python.md").write_text(
        "Python is great for data. Python is easy.", encoding="utf-8"
    )
    (tmp_path / "js.md").write_text(
        "JavaScript runs in the browser. JavaScript is everywhere.",
        encoding="utf-8",
    )
    (tmp_path / "notes.md").write_text(
        "I use Python and JavaScript for web projects.", encoding="utf-8"
    )
    return tmp_path


def paths(hits):
    return [hit.path for hit in hits]


# -- building -------------------------------------------------------------


def test_build_indexes_all_text_files(folder):
    index = Index.build(folder)
    assert index.num_docs == 3
    assert set(index.doc_lengths) == {"python.md", "js.md", "notes.md"}


def test_postings_record_frequency_and_positions(folder):
    index = Index.build(folder)
    # "Python is great for data. Python is easy." -> "python" is word 0 and word 5
    assert index.postings["python"]["python.md"] == [0, 5]
    assert len(index.postings["python"]["notes.md"]) == 1


def test_build_reads_subfolders_and_skips_other_files(folder):
    (folder / "sub").mkdir()
    (folder / "sub" / "deep.txt").write_text("deep python", encoding="utf-8")
    (folder / "image.png").write_text("python", encoding="utf-8")
    (folder / ".hidden").mkdir()
    (folder / ".hidden" / "secret.md").write_text("python", encoding="utf-8")

    index = Index.build(folder)

    assert "sub/deep.txt" in index.doc_lengths
    assert "image.png" not in index.doc_lengths
    assert ".hidden/secret.md" not in index.doc_lengths


def test_build_rejects_a_missing_folder(tmp_path):
    with pytest.raises(NotADirectoryError):
        Index.build(tmp_path / "nope")


# -- searching ------------------------------------------------------------


def test_results_are_ranked_and_non_matching_files_left_out(folder):
    hits = Index.build(folder).search("python data")
    assert paths(hits) == ["python.md", "notes.md"]
    assert hits[0].score > hits[1].score > 0


def test_rare_word_outweighs_common_word(folder):
    hits = Index.build(folder).search("javascript browser")
    assert hits[0].path == "js.md"


def test_search_is_case_insensitive(folder):
    index = Index.build(folder)
    assert paths(index.search("PYTHON")) == paths(index.search("python"))


def test_shorter_document_wins_for_the_same_word():
    index = Index()
    index.add_document("short", "python")
    index.add_document("long", "python " + "filler " * 50)
    assert paths(index.search("python")) == ["short", "long"]


def test_empty_and_filler_only_queries_return_nothing(folder):
    index = Index.build(folder)
    assert index.search("") == []
    assert index.search("the and for") == []
    assert index.search("nonexistentword") == []


def test_top_k_limits_results():
    index = Index()
    for i in range(5):
        index.add_document(f"doc{i}", "common word")
    assert len(index.search("common", top_k=2)) == 2
    assert index.search("common", top_k=0) == []


def test_results_have_snippets(folder):
    hits = Index.build(folder).search("browser")
    assert "browser" in hits[0].snippet


def test_snippet_works_for_in_memory_documents():
    index = Index()
    index.add_document("a", "some text about pandas")
    assert "pandas" in index.search("pandas")[0].snippet


# -- phrase queries -------------------------------------------------------


def test_phrase_query_needs_words_side_by_side():
    index = Index()
    index.add_document("d1", "binary search tree is fast")
    index.add_document("d2", "search the binary tree")

    assert set(paths(index.search("binary search"))) == {"d1", "d2"}
    assert paths(index.search('"binary search"')) == ["d1"]


def test_phrase_query_with_filler_words():
    index = Index()
    index.add_document("d1", "the state of the art")
    index.add_document("d2", "state art")

    assert paths(index.search('"state of the art"')) == ["d1"]


def test_phrase_and_extra_word_can_be_combined():
    index = Index()
    index.add_document("d1", "binary search in python")
    index.add_document("d2", "binary search in java")

    # Both contain the phrase; the one that also has "python" ranks first.
    assert paths(index.search('"binary search" python')) == ["d1", "d2"]


# -- changing documents ---------------------------------------------------


def test_adding_a_document_again_replaces_it():
    index = Index()
    index.add_document("a", "apple")
    index.add_document("a", "banana")

    assert index.num_docs == 1
    assert index.search("apple") == []
    assert paths(index.search("banana")) == ["a"]


def test_remove_document_cleans_up_words():
    index = Index()
    index.add_document("a", "unique shared")
    index.add_document("b", "shared")
    index.remove_document("a")

    assert index.num_docs == 1
    assert "unique" not in index.postings
    assert paths(index.search("shared")) == ["b"]
    index.remove_document("missing")  # unknown ids are ignored


# -- custom tokenizers ----------------------------------------------------


def test_custom_tokenizer_can_keep_filler_words():
    def keep_everything(text):
        return [(word, i) for i, word in enumerate(text.lower().split())]

    index = Index(tokenizer=keep_everything)
    index.add_document("a", "the cat")
    assert paths(index.search("the")) == ["a"]
    assert Index().search("the") == []


# -- saving and loading ---------------------------------------------------


def test_save_and_load_give_the_same_results(folder, tmp_path):
    original = Index.build(folder)
    saved = tmp_path / "index.json"
    original.save(saved)
    loaded = Index.load(saved)

    assert loaded.num_docs == original.num_docs
    assert loaded.num_terms == original.num_terms
    for query in ["python data", "javascript", '"great for data"']:
        assert loaded.search(query) == original.search(query)


def test_save_and_load_keep_cyrillic_text(tmp_path):
    index = Index()
    index.add_document("uz.md", "салом dunyo")
    saved = tmp_path / "index.json"
    index.save(saved)

    assert "салом" in saved.read_text(encoding="utf-8")
    assert paths(Index.load(saved).search("салом")) == ["uz.md"]


def test_load_rejects_unknown_format(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": 99}), encoding="utf-8")
    with pytest.raises(ValueError):
        Index.load(bad)


def test_load_accepts_a_tokenizer(folder, tmp_path):
    saved = tmp_path / "index.json"
    Index.build(folder).save(saved)
    loaded = Index.load(saved, tokenizer=tokenize)
    assert paths(loaded.search("browser")) == ["js.md"]
