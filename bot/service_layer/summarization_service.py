from __future__ import annotations

import asyncio
import re

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

_MODEL_NAME = "IlyaGusev/rut5_base_sum_gazeta"
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


class SummarizationService:
    """Wraps a small Russian summarization model (rut5_base_sum_gazeta),
    loaded once at startup — same in-process pattern as TranscriptionService,
    no separate service to run or pay for.

    The model has a fixed input window (~600 tokens). A long voice message's
    transcript can easily exceed that, so `summarize()` chunks the text into
    pieces that fit, summarizes each independently, then recursively
    summarizes the combined chunk-summaries until the result is short enough
    to be the final answer — the standard map-reduce shape for summarizing
    past a model's context limit. Short transcripts (the common case) take
    the single-chunk path and cost one inference call, same as before.
    """

    _MAX_INPUT_TOKENS = 550
    _CHUNK_TARGET_TOKENS = 450

    def __init__(self) -> None:
        self._tokenizer = AutoTokenizer.from_pretrained(_MODEL_NAME)
        self._model = AutoModelForSeq2SeqLM.from_pretrained(_MODEL_NAME)
        self._lock = asyncio.Lock()

    def _token_count(self, text: str) -> int:
        return len(self._tokenizer(text, add_special_tokens=False)["input_ids"])

    def _summarize_chunk_sync(self, text: str) -> str:
        inputs = self._tokenizer(text, return_tensors="pt", max_length=self._MAX_INPUT_TOKENS, truncation=True)
        output_ids = self._model.generate(**inputs, max_length=150, num_beams=4, no_repeat_ngram_size=3)
        return self._tokenizer.decode(output_ids[0], skip_special_tokens=True)

    def _split_into_chunks(self, text: str) -> list[str]:
        """Groups whole sentences into chunks up to `_CHUNK_TARGET_TOKENS`
        each, so a chunk boundary never lands mid-sentence."""
        sentences = [s for s in _SENTENCE_SPLIT.split(text.strip()) if s]
        chunks: list[str] = []
        current: list[str] = []
        current_tokens = 0
        for sentence in sentences:
            sentence_tokens = self._token_count(sentence)
            if current and current_tokens + sentence_tokens > self._CHUNK_TARGET_TOKENS:
                chunks.append(" ".join(current))
                current, current_tokens = [], 0
            current.append(sentence)
            current_tokens += sentence_tokens
        if current:
            chunks.append(" ".join(current))
        return chunks or [text]

    def _summarize_sync(self, text: str) -> str:
        if self._token_count(text) <= self._MAX_INPUT_TOKENS:
            return self._summarize_chunk_sync(text)

        chunks = self._split_into_chunks(text)
        if len(chunks) == 1:
            # A single sentence longer than the budget on its own — the
            # model call below truncates it rather than looping forever.
            return self._summarize_chunk_sync(chunks[0])

        combined = " ".join(self._summarize_chunk_sync(chunk) for chunk in chunks)
        return self._summarize_sync(combined)

    async def summarize(self, text: str) -> str:
        async with self._lock:
            return await asyncio.to_thread(self._summarize_sync, text)
