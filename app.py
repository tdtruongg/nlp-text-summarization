"""Gradio demo: compare extractive and abstractive summaries side by side.

pip install -e ".[models,app]" && python app.py
"""

import gradio as gr

from summarization.abstractive import PRESETS, Seq2SeqSummarizer
from summarization.extractive import Lead, TextRank

_cache: dict[str, Seq2SeqSummarizer] = {}


def summarize(text: str, k: int, model: str) -> tuple[str, str, str]:
    if model not in _cache:
        _cache[model] = Seq2SeqSummarizer.from_preset(model)
    return Lead(k)(text), TextRank(k)(text), _cache[model](text)


demo = gr.Interface(
    fn=summarize,
    inputs=[
        gr.Textbox(lines=14, label="Article"),
        gr.Slider(1, 6, value=3, step=1, label="Sentences (extractive)"),
        gr.Dropdown(list(PRESETS), value="bart", label="Abstractive model"),
    ],
    outputs=[gr.Textbox(label="Lead-k"), gr.Textbox(label="TextRank + MMR"), gr.Textbox(label="Abstractive")],
    title="Extractive vs. abstractive summarisation",
)

if __name__ == "__main__":
    demo.launch()
