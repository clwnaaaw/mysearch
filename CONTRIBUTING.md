# Contributing

Thanks for helping with mysearch. Small, focused changes are easiest to review.

## Setup

```
git clone https://github.com/clwnaaaw/mysearch.git
cd mysearch
pip install -e ".[dev]"
python -m pytest
```

All tests should pass before you start.

## Making a change

1. Open an issue describing what you want to change, or pick an existing one.
2. Create a branch for your change.
3. Add or update tests in `tests/` for any change in behaviour.
4. Run `python -m pytest` and make sure everything passes.
5. Open a pull request that explains what changed and why.

## Good places to start

- Add words to, or a new language for, the tokenizer in
  `src/mysearch/tokenizer.py`. A tokenizer is a function returning
  `(term, position)` pairs; see the README.
- Improve the snippets in `src/mysearch/snippets.py`.
- Add tests for edge cases you find.

## Style

- Keep the project free of runtime dependencies.
- Follow the existing code style: type hints, short functions, docstrings for
  public functions.
