"""Запись строк в Google Таблицу (сервисный аккаунт, credentials.json)."""
import logging
from pathlib import Path
from typing import Any, List, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

SCOPES = ("https://www.googleapis.com/auth/spreadsheets",)

_PROJECT_DIR = Path(__file__).resolve().parent


def _resolve_credentials_path(credentials_path: str) -> Path:
    """Относительные пути считаются от папки проекта (рядом с bot.py / sheets_sync.py)."""
    p = Path(credentials_path)
    if p.is_absolute():
        return p
    return _PROJECT_DIR / p


def append_row(
    credentials_path: str,
    spreadsheet_id: str,
    sheet_range: str,
    values: List[Any],
) -> Optional[str]:
    """
    Добавляет одну строку в конец таблицы.
    При ошибке возвращает текст ошибки для пользователя, иначе None.
    """
    try:
        creds_file = _resolve_credentials_path(credentials_path)
        creds = service_account.Credentials.from_service_account_file(
            str(creds_file), scopes=SCOPES
        )
        service = build("sheets", "v4", credentials=creds, cache_discovery=False)
        body = {"values": [values]}
        (
            service.spreadsheets()
            .values()
            .append(
                spreadsheetId=spreadsheet_id,
                range=sheet_range,
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body=body,
            )
            .execute()
        )
        return None
    except FileNotFoundError:
        tried = _resolve_credentials_path(credentials_path)
        msg = (
            f"Файл ключей не найден (искали: {tried}). "
            "Положите credentials.json в папку проекта my-tg-bot рядом с bot.py."
        )
        logger.error("credentials not found at %s", tried)
        return msg
    except HttpError as e:
        msg = f"Ошибка Google Sheets API: {e.reason or e}"
        logger.exception("HttpError при записи в таблицу")
        return msg
    except Exception as e:  # noqa: BLE001
        msg = f"Не удалось записать в таблицу: {e}"
        logger.exception("Ошибка при записи в таблицу")
        return msg
