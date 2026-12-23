import pytest

from mysearch.cli import main


@pytest.fixture
def notes(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "trees.md").write_text(
        "A binary search tree keeps smaller keys on the left.", encoding="utf-8"
    )
    (folder / "search.md").write_text(
        "Binary search halves the range at every step.", encoding="utf-8"
    )
    (folder / "other.txt").write_text("Nothing relevant here.", encoding="utf-8")
    return folder


def run(args, capsys):
    code = main(args)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_index_then_query(notes, tmp_path, capsys):
    index_file = str(tmp_path / "idx.json")

    code, out, _ = run(["index", str(notes), "--index", index_file], capsys)
    assert code == 0
    assert out.startswith("Indexed 3 files")

    code, out, _ = run(["query", "binary search", "--index", index_file], capsys)
    assert code == 0
    assert out.splitlines()[0].startswith("1. ")
    assert "score" in out
    assert "other.txt" not in out
    assert "binary search" in out.lower()


def test_phrase_query_from_the_command_line(notes, tmp_path, capsys):
    index_file = str(tmp_path / "idx.json")
    run(["index", str(notes), "--index", index_file], capsys)

    code, out, _ = run(["query", '"search tree"', "--index", index_file], capsys)
    assert code == 0
    assert "trees.md" in out
    assert "search.md" not in out


def test_top_limits_the_number_of_results(notes, tmp_path, capsys):
    index_file = str(tmp_path / "idx.json")
    run(["index", str(notes), "--index", index_file], capsys)

    _, out, _ = run(["query", "binary", "--index", index_file, "--top", "1"], capsys)
    ranked = [line for line in out.splitlines() if line[:1].isdigit()]
    assert len(ranked) == 1


def test_query_without_results(notes, tmp_path, capsys):
    index_file = str(tmp_path / "idx.json")
    run(["index", str(notes), "--index", index_file], capsys)

    code, out, _ = run(["query", "zzzz", "--index", index_file], capsys)
    assert code == 0
    assert out.strip() == "No results for: zzzz"


def test_query_with_missing_index_fails_clearly(tmp_path, capsys):
    code, _, err = run(["query", "x", "--index", str(tmp_path / "none.json")], capsys)
    assert code == 2
    assert "mysearch index" in err


def test_query_with_broken_index_fails_clearly(tmp_path, capsys):
    broken = tmp_path / "broken.json"
    broken.write_text("not json", encoding="utf-8")
    code, _, err = run(["query", "x", "--index", str(broken)], capsys)
    assert code == 2
    assert "could not read" in err


def test_index_of_missing_folder_fails_clearly(tmp_path, capsys):
    code, _, err = run(
        ["index", str(tmp_path / "nope"), "--index", str(tmp_path / "i.json")], capsys
    )
    assert code == 2
    assert "not a folder" in err
