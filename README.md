# mysearch

A small local full-text search engine for Markdown and text files, written in
Python with no dependencies. It builds an inverted index of a folder and ranks
results with [BM25](https://en.wikipedia.org/wiki/Okapi_BM25), so the file that
is most about your query comes first instead of every match in file order.

## Features

- BM25 ranking: rare words count more, repeated words help with diminishing
  returns, and very long files are penalized
- Phrase queries with double quotes, such as `"binary search"`
- A snippet of text around the match under each result
- The index is saved to disk as JSON, so you index once and search many times
- A command-line tool and a Python API
- Pluggable tokenizers
- Works on any `.md` and `.txt` file, including Cyrillic text
- Uzbek mode: `salom` and `салом` are the same word

## Install

Requires Python 3.9 or newer.

```
git clone https://github.com/clwnaaaw/mysearch.git
cd mysearch
pip install -e .
```

## Command line

Index a folder once, then query it:

```
$ mysearch index ./notes
Indexed 4 files, 33 unique terms in 0.00s

$ mysearch query '"binary search"'
1. algorithms/search.md  score 0.75
   Binary search halves the range at every step. It needs a sorted list.
2. interview/prep.md     score 0.71
   Before the interview, review tree traversal and binary search. Also practice recursion.
3. algorithms/trees.md   score 0.54
   A binary search tree keeps smaller keys in the left subtree and larger keys in the right. Lookups fo...
```

- Words without quotes match any file containing at least one of them; files
  with more of the rarer words rank higher.
- Words in double quotes are a phrase: they must appear next to each other.
- `--top N` sets the number of results (default 10).
- `index --uz` matches Uzbek words in Latin and Cyrillic script; the choice is
  saved in the index, so `query` needs no extra flag.
- `--index FILE` chooses where the index is saved or read (default
  `.mysearch.json` in the current folder).

You can also run it as `python -m mysearch`.

## Python API

```python
from mysearch import Index

index = Index.build("./notes")
index.save("notes.json")

index = Index.load("notes.json")
for hit in index.search('"binary search"', top_k=5):
    print(hit.path, round(hit.score, 2))
    print(hit.snippet)
```

Documents can also be added from memory with `index.add_document(id, text)`
and removed with `index.remove_document(id)`.

### Custom tokenizers

A tokenizer is a function that takes text and returns a list of
`(term, position)` pairs. Pass your own when building or loading an index:

```python
def whitespace_tokenizer(text):
    return [(word, i) for i, word in enumerate(text.lower().split())]

index = Index.build("./notes", tokenizer=whitespace_tokenizer)
index.save("notes.json")
index = Index.load("notes.json", tokenizer=whitespace_tokenizer)
```

Load an index with the same tokenizer it was built with.

## How it works

1. **Indexing.** Each file is lowercased and split into words, and common
   filler words such as "the" and "is" are dropped. For every word the index
   stores which files contain it and at which positions, plus each file's
   length.
2. **Searching.** The query goes through the same tokenizer. Only the files
   that contain a query word are looked at, and each one is scored with BM25:

   ```
   score = sum over query words of
       IDF(word) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / avg_length))
   ```

   `tf` is how often the word appears in the file, with defaults `k1 = 1.5`
   and `b = 0.75`. For phrases, the stored positions check that the words are
   adjacent.

## Project layout

```
src/mysearch/
  tokenizer.py   text -> (term, position) pairs
  index.py       inverted index, search, phrase queries
  bm25.py        the ranking function
  snippets.py    text around a match
  storage.py     save and load the index as JSON
  cli.py         the mysearch command
tests/           pytest test suite
```

## Development

```
pip install -e ".[dev]"
python -m pytest
```

Tests run automatically on every push and pull request with GitHub Actions.
See [CONTRIBUTING.md](CONTRIBUTING.md) for how to contribute.

## Ideas for later

- Re-indexing only the files that changed
- Benchmarks against `grep`

## License

[MIT](LICENSE)
