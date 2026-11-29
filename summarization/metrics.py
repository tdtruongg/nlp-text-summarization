"""ROUGE scoring with bootstrap confidence intervals."""

from __future__ import annotations

import numpy as np

ROUGE_TYPES = ("rouge1", "rouge2", "rougeLsum")


def _prepare(text: str) -> str:
    # rougeLsum expects one sentence per line
    from .text import split_sentences

    return "\n".join(split_sentences(text))


def rouge_per_example(predictions: list[str], references: list[str], use_stemmer: bool = True) -> dict[str, np.ndarray]:
    """F1 scores per example for ROUGE-1/2/Lsum (values in [0, 1])."""
    from rouge_score import rouge_scorer

    if len(predictions) != len(references):
        raise ValueError("predictions and references must have the same length")
    scorer = rouge_scorer.RougeScorer(list(ROUGE_TYPES), use_stemmer=use_stemmer)
    out = {k: np.zeros(len(predictions)) for k in ROUGE_TYPES}
    for i, (p, r) in enumerate(zip(predictions, references, strict=True)):
        scores = scorer.score(_prepare(r), _prepare(p))
        for k in ROUGE_TYPES:
            out[k][i] = scores[k].fmeasure
    return out


def bootstrap_ci(
    values: np.ndarray, n_resamples: int = 1000, alpha: float = 0.05, seed: int = 0
) -> tuple[float, float]:
    """Percentile bootstrap confidence interval of the mean."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(n_resamples, len(values)))
    means = values[idx].mean(axis=1)
    return float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def summarize_scores(per_example: dict[str, np.ndarray]) -> dict[str, dict[str, float]]:
    """Mean and 95% CI (x100, the convention used in summarisation papers)."""
    report = {}
    for k, v in per_example.items():
        lo, hi = bootstrap_ci(v)
        report[k] = {"mean": 100 * float(v.mean()), "ci_low": 100 * lo, "ci_high": 100 * hi}
    return report
