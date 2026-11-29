# Extractive vs. Abstractive Text Summarization

[![CI](https://github.com/tdtruongg/nlp-text-summarization/actions/workflows/ci.yml/badge.svg)](https://github.com/tdtruongg/nlp-text-summarization/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Transformers](https://img.shields.io/badge/%F0%9F%A4%97-Transformers-yellow)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tdtruongg/nlp-text-summarization/blob/main/notebooks/02_benchmark_colab.ipynb)

A small, reproducible benchmark comparing **extractive** summarisers (which copy the most important sentences) with **abstractive** ones (which generate new text) on news articles, in **English (CNN/DailyMail)** and **Vietnamese (ViT5)**.

| Family | Method | Idea |
|---|---|---|
| Extractive | **Lead-3** | First 3 sentences. A strong news baseline because the lede carries the key facts |
| Extractive | **TextRank + MMR** | PageRank on a TF-IDF sentence-similarity graph; MMR removes redundant picks. No model, runs on CPU |
| Extractive | **Embedding centroid + MMR** | Sentences closest to the document centroid in a sentence-embedding space |
| Abstractive | **T5-base** | Text-to-text Transformer (`summarize:` prefix) |
| Abstractive | **BART-large-CNN** | Denoising seq2seq model fine-tuned on CNN/DailyMail |
| Abstractive | **ViT5** | `VietAI/vit5-base-vietnews-summarization` for Vietnamese news |

## Results

CNN/DailyMail `test[:500]`. Scores are F1 × 100, shown as mean ± half-width of the 95% bootstrap CI.

| Method | Type | ROUGE-1 | ROUGE-2 | ROUGE-Lsum | Avg. words | Latency / doc |
|---|---|---|---|---|---|---|
| lead | extractive | _run benchmark_ | | | | |
| textrank | extractive | | | | | |
| embedding | extractive | | | | | |
| t5 | abstractive | | | | | |
| bart | abstractive | | | | | |

Reproduce on a free Colab GPU with the badge above, or locally:

```bash
python -m summarization.benchmark --methods lead textrank embedding t5 bart --n 500
```

The command prints this table and saves per-method scores and sample outputs to `results/`.

## Quick start

```bash
pip install -e ".[models,dev]"

python - <<'EOF'
from summarization.extractive import TextRank
from summarization.abstractive import Seq2SeqSummarizer

article = open("article.txt").read()
print(TextRank(k=3)(article))
print(Seq2SeqSummarizer.from_preset("bart")(article))
EOF

python app.py          # Gradio demo comparing the methods side by side (needs ".[app]")
```

## What changed from the first notebook

[`notebooks/01_bert_vs_t5_exploration.ipynb`](notebooks/01_bert_vs_t5_exploration.ipynb) was my first experiment: BERT-`[CLS]` sentence ranking vs. T5 on 100 articles. While refactoring it into a package I fixed several methodological issues:

1. **Weak sentence representation.** A raw `[CLS]` vector from non-fine-tuned BERT is a poor sentence embedding. It is now replaced by a sentence-embedding model, with MMR to avoid near-duplicate sentences.
2. **Truncated document vector.** The document embedding only covered the first 512 tokens. The centroid now covers the whole article.
3. **No baselines.** Lead-3 is notoriously hard to beat on news, so without it the comparison was not meaningful. Lead-3 and TextRank are now included.
4. **Single number, no uncertainty.** The benchmark now reports ROUGE-1/2/Lsum with bootstrap confidence intervals, average summary length (ROUGE favours longer outputs) and latency.
5. **Speed.** Generation is batched and runs on GPU/MPS when available.

## Project structure

```text
summarization/
  text.py          sentence splitting (NLTK punkt if available, offline regex fallback incl. Vietnamese)
  extractive.py    Lead-k, TextRank (+MMR), embedding centroid (+MMR)
  abstractive.py   batched Hugging Face seq2seq wrapper + presets (t5, bart, pegasus, vit5)
  metrics.py       ROUGE-1/2/Lsum per example, bootstrap CI
  benchmark.py     CLI: dataset -> predictions -> scores -> Markdown table + JSON
notebooks/
  01_bert_vs_t5_exploration.ipynb   original experiment (annotated)
  02_benchmark_colab.ipynb          one-click GPU benchmark
app.py             Gradio demo
tests/             unit tests (run offline, no model downloads)
```

## Development

```bash
ruff check . && ruff format --check .
pytest -q
```

## References

- Mihalcea & Tarau, *TextRank: Bringing Order into Texts*, EMNLP 2004.
- Raffel et al., *Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer* (T5), JMLR 2020.
- Lewis et al., *BART: Denoising Sequence-to-Sequence Pre-training*, ACL 2020.
- Phan et al., *ViT5: Pretrained Text-to-Text Transformer for Vietnamese Language Generation*, NAACL SRW 2022.
