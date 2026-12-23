"""Cut a short piece of text around the first match, for showing in results."""

from __future__ import annotations

import re
from typing import Iterable, Optional

from .tokenizer import Tokenizer


_WORDS = re.compile(r"\w+(?:['`\u2018\u2019\u02bb\u02bc]\w+)*")


def make_snippet(
    text: str,
    needles: Iterable[str],
    width: int = 100,
    tokenizer: Optional[Tokenizer] = None,
) -> str:
    """Return about ``width`` characters of ``text`` around the first match.

    ``needles`` are the words or phrases to look for (case-insensitive,
    whole words only). With a ``tokenizer``, a word that gives the same term
    as a needle also counts, for example the same word in another script.
    If none is found, the start of the text is returned instead.
    """
    flat = " ".join(text.split())
    if not flat:
        return ""

    unique = sorted({n for n in needles if n}, key=len, reverse=True)
    match = None
    if unique:
        pattern = "|".join(re.escape(n) for n in unique)
        match = re.search(rf"(?<!\w)(?:{pattern})(?!\w)", flat, re.IGNORECASE)

    if match is None and tokenizer is not None:
        wanted = {term for needle in unique for term, _ in tokenizer(needle)}
        match = next(
            (
                word
                for word in _WORDS.finditer(flat)
                if any(term in wanted for term, _ in tokenizer(word.group()))
            ),
            None,
        )

    if match is None:
        start, end = 0, min(len(flat), width)
    else:
        centre = (match.start() + match.end()) // 2
        start = max(0, centre - width // 2)
        end = min(len(flat), start + width)
        start = max(0, end - width)

    snippet = flat[start:end].strip()
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(flat) else ""
    return f"{prefix}{snippet}{suffix}"
