"""Extractive summarisers: pick the most informative sentences from the source.

* ``Lead``             - first k sentences (a strong baseline on news, where the lede carries the facts)
* ``TextRank``         - PageRank over a TF-IDF cosine-similarity sentence graph (no model, no GPU)
* ``EmbeddingCentroid``- sentences closest to the document centroid in a sentence-embedding space,
                         with MMR to avoid picking near-duplicate sentences

All return the selected sentences in their original order.
"""

from __future__ import annotations

import numpy as np

from .text import split_sentences


class Lead:
    name = "lead"

    def __init__(self, k: int = 3):
        self.k = k

    def __call__(self, document: str) -> str:
        return " ".join(split_sentences(document)[: self.k])


def _pagerank(sim: np.ndarray, damping: float = 0.85, tol: float = 1e-6, max_iter: int = 200) -> np.ndarray:
    n = len(sim)
    W = sim.copy()
    np.fill_diagonal(W, 0.0)
    row = W.sum(axis=1, keepdims=True)
    W = np.divide(W, row, out=np.full_like(W, 1.0 / n), where=row > 0)  # dangling nodes -> uniform
    score = np.full(n, 1.0 / n)
    for _ in range(max_iter):
        new = (1 - damping) / n + damping * W.T @ score
        if np.abs(new - score).sum() < tol:
            return new
        score = new
    return score


def _mmr(scores: np.ndarray, sim: np.ndarray, k: int, lam: float) -> list[int]:
    """Maximal Marginal Relevance: trade off relevance against redundancy."""
    chosen: list[int] = []
    candidates = list(range(len(scores)))
    while candidates and len(chosen) < k:

        def value(i: int) -> float:
            redundancy = max((sim[i, j] for j in chosen), default=0.0)
            return lam * scores[i] - (1 - lam) * redundancy

        best = max(candidates, key=value)
        chosen.append(best)
        candidates.remove(best)
    return sorted(chosen)


class TextRank:
    name = "textrank"

    def __init__(self, k: int = 3, mmr_lambda: float = 0.7):
        self.k, self.mmr_lambda = k, mmr_lambda

    def __call__(self, document: str) -> str:
        from sklearn.feature_extraction.text import TfidfVectorizer

        sents = split_sentences(document)
        if len(sents) <= self.k:
            return " ".join(sents)
        tfidf = TfidfVectorizer(lowercase=True, sublinear_tf=True).fit_transform(sents)
        sim = (tfidf @ tfidf.T).toarray()
        scores = _pagerank(sim)
        scores = scores / scores.max()
        return " ".join(sents[i] for i in _mmr(scores, sim, self.k, self.mmr_lambda))


class EmbeddingCentroid:
    """Rank sentences by cosine similarity to the mean document embedding.

    Improves on the first notebook version, which compared each sentence with the BERT
    ``[CLS]`` vector of the truncated document: raw ``[CLS]`` of a non-fine-tuned BERT is a
    poor sentence representation, and truncation at 512 tokens ignored the end of long
    articles. Here every sentence is embedded with a sentence-embedding model and the
    centroid covers the whole article.
    """

    name = "embedding"

    def __init__(self, k: int = 3, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", mmr_lambda: float = 0.7):
        from sentence_transformers import SentenceTransformer

        self.k, self.mmr_lambda = k, mmr_lambda
        self.model = SentenceTransformer(model_name)

    def __call__(self, document: str) -> str:
        sents = split_sentences(document)
        if len(sents) <= self.k:
            return " ".join(sents)
        emb = self.model.encode(sents, normalize_embeddings=True, batch_size=64)
        centroid = emb.mean(axis=0)
        centroid /= np.linalg.norm(centroid) + 1e-12
        scores = emb @ centroid
        return " ".join(sents[i] for i in _mmr(scores, emb @ emb.T, self.k, self.mmr_lambda))
