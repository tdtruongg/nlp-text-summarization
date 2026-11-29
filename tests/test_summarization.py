import numpy as np
import pytest

from summarization.benchmark import to_markdown
from summarization.extractive import Lead, TextRank, _mmr, _pagerank
from summarization.metrics import bootstrap_ci, rouge_per_example, summarize_scores
from summarization.text import _regex_split, split_sentences

DOC = (
    "The city council approved a new budget on Monday. The plan raises spending on public transport by 12 percent. "
    "Mr. Smith, the council chair, said buses will run every ten minutes. Critics argue the budget ignores housing. "
    "The weather was sunny. Public transport ridership has grown for three straight years. "
    "The new bus routes will start in January."
)


def test_regex_split_handles_abbreviations():
    sents = _regex_split(DOC)
    assert len(sents) == 7
    assert sents[2].startswith("Mr. Smith")


def test_vietnamese_sentences():
    assert len(split_sentences("Hà Nội mưa to. Giao thông ùn tắc. Người dân đi làm muộn!")) == 3


def test_lead_returns_first_k():
    assert Lead(2)(DOC) == " ".join(split_sentences(DOC)[:2])


def test_textrank_selects_k_in_original_order():
    sents = split_sentences(DOC)
    summary = TextRank(k=3)(DOC)
    picked = [s for s in sents if s in summary]
    assert len(picked) == 3
    assert [sents.index(s) for s in picked] == sorted(sents.index(s) for s in picked)
    assert "The weather was sunny." not in summary  # off-topic sentence is not central


def test_textrank_short_document():
    assert TextRank(k=5)("One sentence only.") == "One sentence only."


def test_pagerank_sums_to_one():
    sim = np.array([[1, 0.5, 0], [0.5, 1, 0.2], [0, 0.2, 1]], dtype=float)
    score = _pagerank(sim)
    assert score.sum() == pytest.approx(1.0) and score.argmax() == 1


def test_mmr_avoids_duplicates():
    scores = np.array([1.0, 0.99, 0.5])
    sim = np.array([[1, 1, 0], [1, 1, 0], [0, 0, 1]], dtype=float)
    assert _mmr(scores, sim, k=2, lam=0.5) == [0, 2]


def test_rouge_and_report():
    per = rouge_per_example(["the cat sat on the mat", "completely different"], ["the cat sat on the mat", "a dog ran"])
    assert per["rouge1"][0] == pytest.approx(1.0) and per["rouge1"][1] == 0.0
    report = summarize_scores(per)
    assert report["rouge1"]["mean"] == pytest.approx(50.0)
    lo, hi = bootstrap_ci(np.array([0.2, 0.4, 0.6]))
    assert lo <= 0.4 <= hi
    md = to_markdown({"methods": {"lead": {"rouge": report, "avg_words": 5, "sec_per_doc": 0.001}}})
    assert md.count("|") > 10 and "extractive" in md
