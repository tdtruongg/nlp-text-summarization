"""Benchmark extractive vs. abstractive summarisers with ROUGE.

Usage::

    python -m summarization.benchmark --methods lead textrank embedding t5 bart --n 500
    python -m summarization.benchmark --dataset <hf_dataset_id> --text-col article --summary-col abstract \
        --methods lead textrank vit5 --n 300                                   # Vietnamese news

Writes ``results/<dataset>_<split>_n<N>.json`` and prints a Markdown table that can be
pasted into the README.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .metrics import ROUGE_TYPES, rouge_per_example, summarize_scores

EXTRACTIVE = {"lead", "textrank", "embedding"}


def build(method: str, k: int):
    from . import extractive

    if method == "lead":
        return extractive.Lead(k)
    if method == "textrank":
        return extractive.TextRank(k)
    if method == "embedding":
        return extractive.EmbeddingCentroid(k)
    from .abstractive import PRESETS, Seq2SeqSummarizer

    if method in PRESETS:
        return Seq2SeqSummarizer.from_preset(method)
    return Seq2SeqSummarizer(method, name=method)  # any HF seq2seq checkpoint id


def run_method(method: str, documents: list[str], k: int) -> tuple[list[str], float]:
    summarizer = build(method, k)
    start = time.perf_counter()
    if hasattr(summarizer, "summarize_batch"):
        preds = summarizer.summarize_batch(documents)
    else:
        preds = [summarizer(d) for d in documents]
    return preds, (time.perf_counter() - start) / max(len(documents), 1)


def to_markdown(results: dict) -> str:
    lines = [
        "| Method | Type | ROUGE-1 | ROUGE-2 | ROUGE-Lsum | Avg. words | Latency / doc |",
        "|---|---|---|---|---|---|---|",
    ]
    for m, r in results["methods"].items():
        cells = [
            f"{r['rouge'][k]['mean']:.2f} ± {(r['rouge'][k]['ci_high'] - r['rouge'][k]['ci_low']) / 2:.2f}"
            for k in ROUGE_TYPES
        ]
        kind = "extractive" if m in EXTRACTIVE else "abstractive"
        lines.append(
            f"| {m} | {kind} | {' | '.join(cells)} | {r['avg_words']:.0f} | {r['sec_per_doc'] * 1000:.0f} ms |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", default="abisee/cnn_dailymail")
    p.add_argument("--config", default="3.0.0", help="dataset config name (abisee/cnn_dailymail: 3.0.0)")
    p.add_argument("--split", default="test")
    p.add_argument("--text-col", default="article")
    p.add_argument("--summary-col", default="highlights")
    p.add_argument("--n", type=int, default=500, help="number of examples (first N of the split)")
    p.add_argument("--k", type=int, default=3, help="sentences selected by extractive methods")
    p.add_argument("--methods", nargs="+", default=["lead", "textrank", "t5"])
    p.add_argument("--out", type=Path, default=Path("results"))
    args = p.parse_args(argv)

    from datasets import load_dataset

    ds = load_dataset(args.dataset, args.config or None, split=f"{args.split}[:{args.n}]")
    documents, references = list(ds[args.text_col]), list(ds[args.summary_col])

    results = {"dataset": args.dataset, "config": args.config, "split": args.split, "n": len(documents), "methods": {}}
    for method in args.methods:
        print(f"-> {method}", flush=True)
        preds, latency = run_method(method, documents, args.k)
        results["methods"][method] = {
            "rouge": summarize_scores(rouge_per_example(preds, references)),
            "avg_words": sum(len(x.split()) for x in preds) / len(preds),
            "sec_per_doc": latency,
            "examples": [{"prediction": preds[i], "reference": references[i]} for i in range(min(3, len(preds)))],
        }

    args.out.mkdir(parents=True, exist_ok=True)
    name = f"{args.dataset.replace('/', '_')}_{args.split}_n{len(documents)}.json"
    (args.out / name).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(to_markdown(results))


if __name__ == "__main__":
    main()
