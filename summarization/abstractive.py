"""Abstractive summarisers built on Hugging Face sequence-to-sequence models."""

from __future__ import annotations

from dataclasses import dataclass, field

PRESETS: dict[str, dict] = {
    # English news
    "t5": {"model": "t5-base", "prefix": "summarize: ", "max_input": 512},
    "bart": {"model": "facebook/bart-large-cnn", "prefix": "", "max_input": 1024},
    "pegasus": {"model": "google/pegasus-cnn_dailymail", "prefix": "", "max_input": 1024},
    # Vietnamese news
    "vit5": {"model": "VietAI/vit5-base-vietnews-summarization", "prefix": "vietnews: ", "max_input": 1024},
}


@dataclass
class Seq2SeqSummarizer:
    """Beam-search generation with batching. Picks CUDA / MPS automatically when available."""

    model_name: str
    prefix: str = ""
    max_input: int = 512
    max_new_tokens: int = 128
    min_new_tokens: int = 30
    num_beams: int = 4
    batch_size: int = 8
    name: str = field(default="seq2seq")

    def __post_init__(self):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        if torch.cuda.is_available():
            self.device = "cuda"
        elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            self.device = "mps"
        else:
            self.device = "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name).to(self.device).eval()

    @classmethod
    def from_preset(cls, preset: str, **kwargs) -> Seq2SeqSummarizer:
        cfg = PRESETS[preset]
        return cls(cfg["model"], prefix=cfg["prefix"], max_input=cfg["max_input"], name=preset, **kwargs)

    def summarize_batch(self, documents: list[str]) -> list[str]:
        import torch

        outputs: list[str] = []
        for start in range(0, len(documents), self.batch_size):
            batch = [self.prefix + d for d in documents[start : start + self.batch_size]]
            enc = self.tokenizer(batch, max_length=self.max_input, truncation=True, padding=True, return_tensors="pt")
            enc = {k: v.to(self.device) for k, v in enc.items()}
            with torch.inference_mode():
                ids = self.model.generate(
                    **enc,
                    num_beams=self.num_beams,
                    max_new_tokens=self.max_new_tokens,
                    min_new_tokens=self.min_new_tokens,
                    no_repeat_ngram_size=3,
                    length_penalty=2.0,
                    early_stopping=True,
                )
            outputs.extend(self.tokenizer.batch_decode(ids, skip_special_tokens=True))
        return [o.strip() for o in outputs]

    def __call__(self, document: str) -> str:
        return self.summarize_batch([document])[0]
