"""
Telegram-бот: акция кампании Тумар — /start пишет визит в Google Таблицу и приветствие.
"""
import asyncio
from datetime import datetime
import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from sheets_sync import append_row

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TOKEN = "8572115382:AAGuwYfpdRKmEO42rtBth1jt8W5mxTCcthY"

# ID таблицы из URL: https://docs.google.com/spreadsheets/d/ВОТ_ЭТОТ_ID/edit
_DEFAULT_SPREADSHEET_ID = "1j0MDcD5LpZLnXopKgeO0Sr5FVumyGLt4F923881XD5Q"
SPREADSHEET_ID = os.environ.get("SPREADSHEET_ID", "").strip() or _DEFAULT_SPREADSHEET_ID
# Лист «Лист1»: A — username, B — телефон (если есть), C — Telegram ID, D — дата/время нажатия /start
_DEFAULT_START_SHEET_RANGE = "Лист1!A:D"
START_SHEET_RANGE = os.environ.get("START_SHEET_RANGE", "").strip() or _DEFAULT_START_SHEET_RANGE
CREDENTIALS_PATH = os.environ.get("CREDENTIALS_PATH", "credentials.json").strip() or "credentials.json"

# Ссылка на плейлист (заглушка; замените позже)
PLAYLIST_URL = "https://vk.com/music/playlist/422585804_95521003_ac8d483c18cc339cfb"
INCIDENT_MAP_URL = "https://urazbayevi2404-droid.github.io/tumar-map"

WELCOME_TEXT = "Привет! Ты попал на акцию гражданской кампании Тумар 🛡️"


def _sheet_text_no_formula(value: str) -> str:
    """Текст в ячейке: ведущий апостроф, чтобы не было #ERROR и лишних формул."""
    if not value or value == "—":
        return "—"
    return value if value.startswith("'") else f"'{value}"


def _username_cell(user) -> str:
    if user.username:
        return f"@{user.username}"
    return "—"


def _phone_from_message(update: Update) -> str:
    """Телефон только если пользователь приложил контакт (в этом сообщении)."""
    msg = update.message
    if not msg or not msg.contact:
        return "—"
    c = msg.contact
    if c.phone_number:
        return _sheet_text_no_formula(c.phone_number)
    return "—"

def _start_datetime_cell() -> str:
    """Дата/время нажатия /start в читаемом виде."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    user = update.effective_user
    if not user:
        return

    username_cell = _username_cell(user)
    phone_cell = _phone_from_message(update)
    tg_id_cell = _sheet_text_no_formula(str(user.id))
    start_dt_cell = _sheet_text_no_formula(_start_datetime_cell())

    row = [username_cell, phone_cell, tg_id_cell, start_dt_cell]

    if SPREADSHEET_ID:
        err = await asyncio.to_thread(
            append_row,
            CREDENTIALS_PATH,
            SPREADSHEET_ID,
            START_SHEET_RANGE,
            row,
        )
        if err:
            logger.error("Запись /start в таблицу: %s", err)
    else:
        logger.warning("SPREADSHEET_ID не задан — строка /start не записана")

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Плейлист безопасности 🎵",
                    url=PLAYLIST_URL,
                )
            ],
            [
                InlineKeyboardButton(
                    "🗺 Карта происшествий",
                    url=INCIDENT_MAP_URL,
                )
            ],
        ]
    )
    await update.message.reply_text(WELCOME_TEXT, reply_markup=keyboard)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    await update.message.reply_text("Чтобы начать, отправь команду /start.")


def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    logger.info("Бот запущен")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
