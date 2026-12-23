"""Turn text into searchable tokens.

A tokenizer is any function that takes a string and returns a list of
``(term, position)`` pairs. Positions count every word in the text,
including filler words that are dropped, so phrase queries still line up.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Callable, List, Tuple

Token = Tuple[str, int]
Tokenizer = Callable[[str], List[Token]]

STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "i",
        "if", "in", "into", "is", "it", "no", "not", "of", "on", "or", "such",
        "that", "the", "their", "then", "there", "these", "they", "this", "to",
        "was", "will", "with",
    }
)

# A word is letters or digits (any script), optionally joined by apostrophes,
# so "o'zbek" and "don't" stay in one piece.
_WORD = re.compile(r"\w+(?:['`\u2018\u2019\u02bb\u02bc]\w+)*", re.UNICODE)
_APOSTROPHES = re.compile(r"[`\u2018\u2019\u02bb\u02bc]")


def tokenize(text: str) -> List[Token]:
    """Lowercase ``text``, split it into words and drop filler words.

    All apostrophe styles are treated as the plain one, ``'``.
    """
    tokens: List[Token] = []
    for position, match in enumerate(_WORD.finditer(text.lower())):
        word = _APOSTROPHES.sub("'", match.group())
        if word not in STOPWORDS:
            tokens.append((word, position))
    return tokens


# -- Uzbek: one term for both scripts --------------------------------------

_CYRILLIC_TO_LATIN = {
    "\u0430": "a", "\u0431": "b", "\u0432": "v", "\u0433": "g", "\u0434": "d",
    "\u0451": "yo", "\u0436": "j", "\u0437": "z", "\u0438": "i", "\u0439": "y",
    "\u043a": "k", "\u043b": "l", "\u043c": "m", "\u043d": "n", "\u043e": "o",
    "\u043f": "p", "\u0440": "r", "\u0441": "s", "\u0442": "t", "\u0443": "u",
    "\u0444": "f", "\u0445": "x", "\u0447": "ch", "\u0448": "sh", "\u0449": "sh",
    "\u044a": "'", "\u044b": "i", "\u044c": "", "\u044d": "e", "\u044e": "yu",
    "\u044f": "ya", "\u045e": "o'", "\u0493": "g'", "\u049b": "q", "\u04b3": "h",
}
_YE = "\u0435"  # Cyrillic "ie": "ye" at the start or after a vowel, else "e"
_TSE = "\u0446"  # "s" at the start, "ts" after a vowel, else "s"
_VOWELS = set("\u0430\u0435\u0451\u0438\u043e\u0443\u044d\u044e\u044f\u045e")


def to_latin(word: str) -> str:
    """Write a lowercase Uzbek Cyrillic word in the Latin alphabet."""
    result = []
    previous = ""
    for char in word:
        if char == _YE:
            after = not previous or previous in _VOWELS or previous in "\u044a\u044c"
            result.append("ye" if after else "e")
        elif char == _TSE:
            result.append("ts" if previous in _VOWELS else "s")
        else:
            result.append(_CYRILLIC_TO_LATIN.get(char, char))
        previous = char
    return "".join(result)


def tokenize_uz(text: str) -> List[Token]:
    """Like :func:`tokenize`, but Uzbek Cyrillic and Latin give the same terms.

    A trailing apostrophe is dropped, so both spellings of "mountain"
    give one term. Russian text is transliterated by the same table: it is
    still searchable, because queries go through this function too.
    """
    text = unicodedata.normalize("NFC", text)
    return [
        (to_latin(term).rstrip("'"), position) for term, position in tokenize(text)
    ]
