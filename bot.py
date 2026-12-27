import asyncio
import base64
import html
import os
import sys
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEB_APP_URL = os.getenv("WEB_APP_URL", "").strip().rstrip("/")
BOT_USERNAME = os.getenv("BOT_USERNAME", "pozdravki_app").strip().lstrip("@")
DEFAULT_RECIPIENT = os.getenv("CARD_RECIPIENT", "тебя").strip() or "тебя"
SENDER_NAME = os.getenv("SENDER_NAME", "твоего человека").strip() or "твоего человека"

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в .env")
if not WEB_APP_URL.startswith("https://"):
    raise RuntimeError("WEB_APP_URL должен начинаться с https:// (Telegram Web App требует HTTPS)")

router = Router()


def encode_recipient(recipient: str) -> str:
    raw = recipient.encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_recipient(payload: str) -> str:
    try:
        token = payload.removeprefix("card_")
        token += "=" * (-len(token) % 4)
        value = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8").strip()
        return value or DEFAULT_RECIPIENT
    except (ValueError, UnicodeError):
        return DEFAULT_RECIPIENT


def share_url(recipient: str = DEFAULT_RECIPIENT) -> str:
    # Share the card itself so the recipient opens it in one tap.
    # The bot link remains available from /start and /card for the sender.
    card_query = f"name={quote(recipient, safe='')}&from={quote(SENDER_NAME, safe='')}"
    card_link = f"{WEB_APP_URL}/?{card_query}"
    share_text = "Я сделал для тебя маленькую открытку к дню рождения и Новому году 💌"
    return f"https://t.me/share/url?url={quote(card_link, safe='')}&text={quote(share_text, safe='')}"


def card_keyboard(recipient: str) -> InlineKeyboardMarkup:
    query = f"name={quote(recipient, safe='')}&from={quote(SENDER_NAME, safe='')}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Открыть открытку ✨", web_app=WebAppInfo(url=f"{WEB_APP_URL}/?{query}"))]
            , [InlineKeyboardButton(text="Отправить ей 💌", url=share_url(recipient))]
        ]
    )


def card_text(recipient: str) -> str:
    safe_recipient = html.escape(recipient)
    title = "Это для тебя 🌹" if recipient == DEFAULT_RECIPIENT else f"<b>{safe_recipient}, это для тебя</b> 🌹"
    return (
        f"{title}\n\n"
        "У меня есть для тебя маленькое чудо.\n"
        "Нажми кнопку — оно откроется ✨"
    )


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    parts = message.text.split(maxsplit=1) if message.text else []
    recipient = decode_recipient(parts[1]) if len(parts) == 2 else DEFAULT_RECIPIENT
    await message.answer(card_text(recipient), reply_markup=card_keyboard(recipient), parse_mode=ParseMode.HTML)


@router.message(Command("share"))
async def share_handler(message: Message) -> None:
    await message.answer(
        "Нажми кнопку ниже и выбери её чат. Она получит ссылку и сразу откроет открытку.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Отправить ей 💌", url=share_url(DEFAULT_RECIPIENT))]]
        ),
    )


@router.message(Command("card"))
async def card_handler(message: Message) -> None:
    # /card Алина — персональная подпись для получателя.
    parts = message.text.split(maxsplit=1) if message.text else []
    recipient = parts[1].strip() if len(parts) == 2 and parts[1].strip() else DEFAULT_RECIPIENT
    await message.answer(card_text(recipient), reply_markup=card_keyboard(recipient), parse_mode=ParseMode.HTML)


@router.message(F.web_app_data)
async def web_app_data_handler(message: Message) -> None:
    # Web App может вернуть короткое подтверждение, если пользователь нажал «обнять».
    await message.answer("Я увидел твою улыбку 💌")


async def main() -> None:
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
