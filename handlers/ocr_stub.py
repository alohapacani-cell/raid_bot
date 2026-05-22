"""Future OCR handler — responds when screenshots are sent."""

from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user
from keyboards.inline import ocr_confirm_kb

router = Router()


@router.message(F.photo)
async def on_photo(message: Message, ctx: AppContext) -> None:
    """Stub: OCR not implemented yet."""
    await ensure_user(message, ctx)
    result = await ctx.parser_service.parse_image(b"")
    if not result.boss_name:
        await message.answer(
            "📷 OCR пока не подключён.\n"
            "Используйте /track или кнопку «☠️ Убит сейчас»."
        )
        return
    await message.answer(
        f"⚠️ Обнаружен босс\n\n{result.boss_name}\n"
        f"Время: {result.kill_time}",
        reply_markup=ocr_confirm_kb(result.boss_id or "0"),
    )
