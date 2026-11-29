"""Sentence splitting that works offline (NLTK punkt is used when it is installed and downloaded)."""

from __future__ import annotations

import re

_ABBREV = {
    "mr",
    "mrs",
    "ms",
    "dr",
    "prof",
    "sr",
    "jr",
    "st",
    "vs",
    "u.s",
    "u.k",
    "inc",
    "ltd",
    "co",
    "no",
    "tp",
    "ths",
    "ts",
}
_SPLIT = re.compile(r"(?<=[.!?…])[\"'”’)\]]*\s+(?=[\"'“‘(\[]?[A-ZÀ-Ỹ0-9])")


def _regex_split(text: str) -> list[str]:
    parts = _SPLIT.split(text.strip())
    sentences: list[str] = []
    for part in parts:
        if sentences:
            last_word = sentences[-1].rstrip(".").rsplit(" ", 1)[-1].lower()
            if last_word in _ABBREV or re.fullmatch(r"[a-z]", last_word):
                sentences[-1] = f"{sentences[-1]} {part}"
                continue
        sentences.append(part)
    return [s.strip() for s in sentences if s.strip()]


def split_sentences(text: str) -> list[str]:
    """Split text into sentences; prefers NLTK punkt, falls back to a regex splitter."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    try:
        import nltk

        return [s.strip() for s in nltk.sent_tokenize(text) if s.strip()]
    except (ImportError, LookupError):
        return _regex_split(text)
