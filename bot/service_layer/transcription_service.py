from __future__ import annotations

import asyncio

from faster_whisper import WhisperModel


class TranscriptionService:
    """Wraps a faster-whisper model, loaded once at startup (loading is slow
    and memory-heavy — reloading it per message would make every voice
    message pay that cost). `transcribe()` runs the actual inference in a
    thread since faster-whisper is a synchronous, CPU-bound call and would
    otherwise block the event loop for every other chat.

    `language="ru"` skips language auto-detection — a reasonable default
    for this bot's audience (see texts.DISPLAY_TZ's own note on that).

    Transcriptions are serialized via `_lock`: CPU inference already uses
    every available core for a single call, so two running at once don't
    parallelize — they just contend for the same cores and both come back
    slower. One at a time gives predictable per-request latency instead;
    everyone still gets their own waiting placeholder immediately, they just
    queue behind whichever transcription is already running.
    """

    def __init__(self, model_size: str) -> None:
        self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
        self._lock = asyncio.Lock()

    def _transcribe_sync(self, file_path: str) -> str:
        segments, _info = self._model.transcribe(file_path, language="ru")
        return " ".join(segment.text.strip() for segment in segments).strip()

    async def transcribe(self, file_path: str) -> str:
        async with self._lock:
            return await asyncio.to_thread(self._transcribe_sync, file_path)
