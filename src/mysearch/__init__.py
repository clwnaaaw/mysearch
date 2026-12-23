"""mysearch: a small local full-text search engine ranked with BM25."""

__version__ = "0.1.0"

from .index import Hit, Index  # noqa: E402
from .tokenizer import tokenize, tokenize_uz  # noqa: E402

__all__ = ["Hit", "Index", "tokenize", "tokenize_uz", "__version__"]
