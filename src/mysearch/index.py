"""The inverted index and search."""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Union

from .bm25 import idf, term_score
from .snippets import make_snippet
from .storage import load_index, save_index
from .tokenizer import Token, Tokenizer, tokenize

DEFAULT_EXTENSIONS = (".md", ".txt")

_PHRASE = re.compile(r'"([^"]+)"')

PathLike = Union[str, Path]


@dataclass(frozen=True)
class Hit:
    """One search result."""

    path: str
    score: float
    snippet: str = ""


class Index:
    """An inverted index over documents, searched with BM25.

    ``postings`` maps each word to ``{document id: [positions]}``. The number
    of positions is the word's frequency in that document.
    """

    def __init__(
        self,
        k1: float = 1.5,
        b: float = 0.75,
        tokenizer: Tokenizer = tokenize,
        root: Optional[str] = None,
    ) -> None:
        self.k1 = k1
        self.b = b
        self.tokenizer = tokenizer
        self.root = root
        self.doc_lengths: Dict[str, int] = {}
        self.postings: Dict[str, Dict[str, List[int]]] = {}
        self._texts: Dict[str, str] = {}

    # -- building ---------------------------------------------------------

    @classmethod
    def build(
        cls,
        root: PathLike,
        extensions: Iterable[str] = DEFAULT_EXTENSIONS,
        **kwargs,
    ) -> "Index":
        """Index every matching file under the folder ``root``.

        Hidden files and folders (names starting with a dot) are skipped.
        Extra keyword arguments (``k1``, ``b``, ``tokenizer``) go to the index.
        """
        root_path = Path(root).resolve()
        if not root_path.is_dir():
            raise NotADirectoryError(f"not a folder: {root}")

        wanted = {ext.lower() for ext in extensions}
        index = cls(root=str(root_path), **kwargs)
        for path in sorted(root_path.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in wanted:
                continue
            relative = path.relative_to(root_path)
            if any(part.startswith(".") for part in relative.parts):
                continue
            try:
                text = path.read_text(encoding="utf-8-sig", errors="replace")
            except OSError as error:
                warnings.warn(f"skipped {relative.as_posix()}: {error.strerror}")
                continue
            index._add(relative.as_posix(), text)
        return index

    def add_document(self, doc_id: str, text: str) -> None:
        """Add (or replace) a document held in memory."""
        self._add(doc_id, text)
        self._texts[doc_id] = text

    def remove_document(self, doc_id: str) -> None:
        """Remove a document from the index. Unknown ids are ignored."""
        if doc_id not in self.doc_lengths:
            return
        del self.doc_lengths[doc_id]
        self._texts.pop(doc_id, None)
        for term in list(self.postings):
            docs = self.postings[term]
            docs.pop(doc_id, None)
            if not docs:
                del self.postings[term]

    def _add(self, doc_id: str, text: str) -> None:
        self.remove_document(doc_id)
        tokens = self.tokenizer(text)
        self.doc_lengths[doc_id] = len(tokens)
        for term, position in tokens:
            self.postings.setdefault(term, {}).setdefault(doc_id, []).append(
                position
            )

    # -- statistics -------------------------------------------------------

    @property
    def num_docs(self) -> int:
        return len(self.doc_lengths)

    @property
    def num_terms(self) -> int:
        return len(self.postings)

    @property
    def avg_doc_length(self) -> float:
        if not self.doc_lengths:
            return 0.0
        return sum(self.doc_lengths.values()) / len(self.doc_lengths)

    # -- searching --------------------------------------------------------

    def search(self, query: str, top_k: int = 10) -> List[Hit]:
        """Return the best ``top_k`` documents for ``query``, best first.

        Words are scored with BM25 and a document needs to contain at least
        one of them. Text in double quotes is a phrase: only documents that
        contain those words next to each other are returned.
        """
        if top_k <= 0:
            return []

        phrases = [p.strip() for p in _PHRASE.findall(query) if p.strip()]
        phrase_tokens = [t for t in (self.tokenizer(p) for p in phrases) if t]

        terms: List[str] = []
        for term, _ in self.tokenizer(query.replace('"', " ")):
            if term not in terms:
                terms.append(term)
        if not terms:
            return []

        candidates = set()
        for term in terms:
            candidates.update(self.postings.get(term, {}))
        if phrase_tokens:
            candidates = {
                doc
                for doc in candidates
                if all(self._has_phrase(doc, pt) for pt in phrase_tokens)
            }

        n_docs = self.num_docs
        avg_len = self.avg_doc_length
        weights = {
            term: idf(n_docs, len(self.postings[term]))
            for term in terms
            if term in self.postings
        }

        scored = []
        for doc in candidates:
            score = 0.0
            for term, weight in weights.items():
                positions = self.postings[term].get(doc)
                if positions:
                    score += term_score(
                        len(positions),
                        self.doc_lengths[doc],
                        avg_len,
                        weight,
                        self.k1,
                        self.b,
                    )
            scored.append((doc, score))
        scored.sort(key=lambda item: (-item[1], item[0]))

        needles = phrases + terms
        return [
            Hit(doc, score, self._snippet(doc, needles))
            for doc, score in scored[:top_k]
        ]

    def _has_phrase(self, doc_id: str, phrase: List[Token]) -> bool:
        first_term, first_pos = phrase[0]
        starts = self.postings.get(first_term, {}).get(doc_id)
        if not starts:
            return False
        rest = []
        for term, position in phrase[1:]:
            positions = self.postings.get(term, {}).get(doc_id)
            if not positions:
                return False
            rest.append((set(positions), position - first_pos))
        return any(
            all(start + offset in positions for positions, offset in rest)
            for start in starts
        )

    def _snippet(self, doc_id: str, needles: List[str]) -> str:
        text = self._texts.get(doc_id)
        if text is None and self.root:
            try:
                text = (Path(self.root) / doc_id).read_text(
                    encoding="utf-8", errors="replace"
                )
            except OSError:
                text = None
        if not text:
            return ""
        return make_snippet(text, needles, tokenizer=self.tokenizer)

    # -- saving -----------------------------------------------------------

    def save(self, path: PathLike) -> None:
        """Write the index to ``path`` as JSON."""
        save_index(self, path)

    @classmethod
    def load(cls, path: PathLike, **kwargs) -> "Index":
        """Read an index saved with :meth:`save`.

        Pass the same ``tokenizer`` you built the index with if it is not
        the default one.
        """
        return load_index(path, cls, **kwargs)
