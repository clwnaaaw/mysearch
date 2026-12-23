"""Save an index to disk as JSON and load it back."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Union

from .tokenizer import tokenize, tokenize_uz

FORMAT_VERSION = 1

# Built-in tokenizers are remembered in the index file by name.
TOKENIZERS = {"default": tokenize, "uz": tokenize_uz}

PathLike = Union[str, Path]


def save_index(index: Any, path: PathLike) -> None:
    """Write ``index`` to ``path`` as UTF-8 JSON."""
    data = {
        "version": FORMAT_VERSION,
        "k1": index.k1,
        "b": index.b,
        "root": index.root,
        "doc_lengths": index.doc_lengths,
        "postings": index.postings,
        "texts": index._texts,
    }
    for name, tokenizer in TOKENIZERS.items():
        if index.tokenizer is tokenizer:
            data["tokenizer"] = name
    Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def load_index(path: PathLike, index_cls: Any, **kwargs: Any) -> Any:
    """Read an index written by :func:`save_index`.

    Extra keyword arguments (such as ``tokenizer``) go to ``index_cls``.
    Raises ``ValueError`` if the file is not a valid index.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != FORMAT_VERSION:
        raise ValueError("unsupported index file format")

    try:
        if "tokenizer" not in kwargs:
            kwargs["tokenizer"] = TOKENIZERS[data.get("tokenizer", "default")]
        index = index_cls(k1=data["k1"], b=data["b"], root=data["root"], **kwargs)
        index.doc_lengths = {
            doc: int(n) for doc, n in data["doc_lengths"].items()
        }
        index.postings = {
            term: {doc: list(positions) for doc, positions in docs.items()}
            for term, docs in data["postings"].items()
        }
        index._texts = dict(data.get("texts", {}))
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("damaged index file") from error
    return index
