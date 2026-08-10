import logging
import tempfile
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message

from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import VoiceCallback
from bot.entrypoints.telegram.render import try_delete
from bot.service_layer.summarization_service import SummarizationService
from bot.service_layer.transcription_service import TranscriptionService

router = Router(name="voice")

logger = logging.getLogger(__name__)


def register_handlers(
    router: Router,
    transcription_service: TranscriptionService,
    summarization_service: SummarizationService,
    bot_username: str,
) -> None:
    """Transcribes voice messages to text.

    Two ways in:
    - Any voice message in a private chat, or in a group with Group Privacy
      turned off for the bot (@BotFather -> Bot Settings -> Group Privacy).
    - Replying to someone else's voice message with "@bot_username" —
      Telegram delivers @-mentions to the bot even with Group Privacy ON
      (same exception it makes for commands and replies to the bot's own
      messages), so this works in any group without touching that setting.

    Registered after every FSM-state router (see main.py) so a voice message
    sent mid-flow (e.g. mid-order, writing to the curator) still hits that
    flow's own handling instead of being swallowed here.
    """

    mention = f"@{bot_username}"

    async def _transcribe_and_reply(voice_message: Message, reply_target: Message, bot: Bot) -> None:
        # CPU transcription of a long voice message can take well over a
        # minute — without this, a slow reply reads as the bot having
        # ignored the message rather than still being on it. A sticker alone
        # doesn't say what's happening, so it goes out together with a text
        # note. Neither can be edited into the final text message (a sticker
        # can't become text; editing the note would still leave the sticker
        # behind), so both are deleted once the real result is ready.
        placeholder_sticker = await reply_target.reply_sticker(texts.VOICE_PROCESSING_STICKER_ID)
        placeholder_text = await reply_target.reply(texts.VOICE_TRANSCRIBING)
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                file_path = Path(tmp_dir) / f"{voice_message.voice.file_id}.oga"
                await bot.download(voice_message.voice.file_id, destination=file_path)
                text = await transcription_service.transcribe(str(file_path))
        except Exception:
            logger.exception("Voice transcription failed")
            await try_delete(placeholder_sticker)
            await try_delete(placeholder_text)
            await reply_target.reply(texts.VOICE_TRANSCRIBE_FAILED, reply_markup=keyboards.back_to_main_keyboard())
            return

        await try_delete(placeholder_sticker)
        await try_delete(placeholder_text)
        if not text:
            await reply_target.reply(texts.VOICE_TRANSCRIBE_EMPTY, reply_markup=keyboards.back_to_main_keyboard())
            return
        await reply_target.reply(
            texts.voice_transcript_text(text), reply_markup=keyboards.voice_transcript_keyboard(), parse_mode="HTML"
        )

    @router.message(F.voice)
    async def transcribe_voice(message: Message, bot: Bot) -> None:
        await _transcribe_and_reply(message, message, bot)

    @router.message(F.reply_to_message.voice, F.text.contains(mention))
    async def transcribe_replied_voice(message: Message, bot: Bot) -> None:
        await _transcribe_and_reply(message.reply_to_message, message, bot)

    @router.callback_query(VoiceCallback.filter(F.action == "summarize"))
    async def summarize_voice_text(callback: CallbackQuery) -> None:
        # The transcript message's own text (see voice_transcript_text) is
        # the source — no need to keep the original around separately.
        header, _, transcript = (callback.message.text or "").partition("\n\n")
        await callback.answer()
        await callback.message.edit_text(texts.VOICE_SUMMARIZING)
        try:
            summary = await summarization_service.summarize(transcript)
        except Exception:
            logger.exception("Voice summarization failed")
            await callback.message.edit_text(texts.VOICE_SUMMARIZE_FAILED, reply_markup=keyboards.back_to_main_keyboard())
            return
        await callback.message.edit_text(
            texts.voice_summary_text(summary), reply_markup=keyboards.back_to_main_keyboard(), parse_mode="HTML"
        )
