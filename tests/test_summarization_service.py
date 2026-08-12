from __future__ import annotations

import pytest

from bot.service_layer.summarization_service import SummarizationService

# Loads real model weights once per test session (already cached locally
# after the first run) — deliberately not mocked: the bug this guards
# against (see _split_oversized_sentence) is specifically about how real
# tokenizer token counts interact with the chunk-splitting logic, which a
# fake tokenizer wouldn't exercise faithfully.


@pytest.fixture(scope="module")
def service() -> SummarizationService:
    return SummarizationService()


def test_split_into_chunks_covers_the_whole_text_when_unpunctuated(service: SummarizationService) -> None:
    # Regression test: a long, sentence-punctuation-free transcript (routine
    # for raw ASR output of someone talking without clear pauses) used to
    # collapse into a single oversized "chunk" that _summarize_chunk_sync's
    # own truncation=True would then silently cut down to _MAX_INPUT_TOKENS
    # — losing everything past that point before the model ever saw it.
    sentence = (
        "мы обсудили проект и решили что нужно урезать бюджет и перенести часть модулей "
        "на следующий квартал "
    )
    text = (sentence * 25).strip()
    total_tokens = service._token_count(text)
    assert total_tokens > service._MAX_INPUT_TOKENS  # long enough to require chunking at all

    chunks = service._split_into_chunks(text)

    assert len(chunks) > 1  # actually got split, not silently left as one oversized piece
    assert all(service._token_count(chunk) <= service._CHUNK_TARGET_TOKENS for chunk in chunks)
    # No content lost: every word from the original survives in some chunk,
    # in order — joining the chunks reconstructs the full input.
    assert " ".join(chunks).split() == text.split()


def test_split_into_chunks_leaves_short_text_alone(service: SummarizationService) -> None:
    text = "Привет! Как твои дела? Всё хорошо, спасибо."
    assert service._split_into_chunks(text) == [text]


def test_split_oversized_sentence_is_a_noop_under_budget(service: SummarizationService) -> None:
    sentence = "Короткое предложение."
    assert service._split_oversized_sentence(sentence) == [sentence]


async def test_summarize_covers_content_from_the_end_of_a_long_unpunctuated_transcript(
    service: SummarizationService,
) -> None:
    # End-to-end: a distinctive marker placed only near the end of a long,
    # unpunctuated transcript must survive into the map-reduce input for the
    # final summarization pass — i.e. it must appear in at least one
    # intermediate chunk, proving it was never silently truncated away.
    filler = "мы долго обсуждали разные детали проекта и разные варианты решений "
    marker = "и в самом конце встречи договорились перенести дедлайн на март"
    text = (filler * 20) + marker

    chunks = service._split_into_chunks(text)

    assert any(marker in chunk for chunk in chunks)
