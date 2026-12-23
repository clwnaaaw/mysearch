"""The BM25 ranking function.

BM25 scores a document for one query word using three ideas:

* rare words count more (inverse document frequency),
* repeating a word helps, but with diminishing returns (``k1``),
* long documents are penalized (``b``).
"""

from __future__ import annotations

import math


def idf(n_docs: int, doc_freq: int) -> float:
    """Inverse document frequency of a word found in ``doc_freq`` documents."""
    return math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))


def term_score(
    tf: int,
    doc_len: int,
    avg_doc_len: float,
    idf_value: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """BM25 score of one query word in one document.

    ``tf`` is how often the word appears in the document, ``doc_len`` the
    document's length in tokens and ``avg_doc_len`` the average length.
    """
    if tf <= 0:
        return 0.0
    if avg_doc_len > 0:
        norm = 1.0 - b + b * (doc_len / avg_doc_len)
    else:
        norm = 1.0
    return idf_value * tf * (k1 + 1.0) / (tf + k1 * norm)
