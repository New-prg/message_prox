from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .config import Settings

__all__ = ["SessionNotAuthorizedError", "UnreadMessage", "build_client", "login_user", "current_user_label", "fetch_unread_messages"]


@dataclass(frozen=True)
class UnreadMessage:
    chat_title: str
    chat_id: int
    unread_count: int
    message_id: int
    sender_id: int | None
    date: datetime | None
    text: str


class SessionNotAuthorizedError(RuntimeError):
    pass


def build_client(settings: Settings) -> Any:
    telethon_module = importlib.import_module("telethon")
    telegram_client_class = getattr(telethon_module, "TelegramClient")
    return telegram_client_class(str(settings.session_path), settings.api_id, settings.api_hash)


async def login_user(
    settings: Settings,
    phone: str,
    code_callback: Callable[[], str],
    password_callback: Callable[[], str],
) -> bool:
    client = build_client(settings)
    await client.connect()
    try:
        if await client.is_user_authorized():
            return False

        sent_code = await client.send_code_request(phone)
        code = code_callback()
        telethon_errors_module = importlib.import_module("telethon.errors")
        session_password_needed_error = getattr(telethon_errors_module, "SessionPasswordNeededError")

        try:
            await client.sign_in(phone=phone, code=code, phone_code_hash=sent_code.phone_code_hash)
        except session_password_needed_error:
            password = password_callback()
            await client.sign_in(password=password)

        return True
    finally:
        await client.disconnect()


async def current_user_label(settings: Settings) -> str | None:
    client = build_client(settings)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            return None

        me = await client.get_me()
        parts = [part for part in [me.first_name, me.last_name] if part]
        if parts:
            return " ".join(parts)
        return me.username or str(me.id)
    finally:
        await client.disconnect()


async def fetch_unread_messages(
    settings: Settings,
    *,
    limit_dialogs: int | None = None,
    limit_messages: int | None = None,
) -> list[UnreadMessage]:
    client = build_client(settings)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise SessionNotAuthorizedError("Session is not authorized. Run the login command first.")

        results: list[UnreadMessage] = []
        dialogs_seen = 0

        async for dialog in client.iter_dialogs():
            if dialog.unread_count <= 0:
                continue

            dialogs_seen += 1
            if limit_dialogs is not None and dialogs_seen > limit_dialogs:
                break

            raw_dialog = getattr(dialog, "dialog", None)
            read_inbox_max_id = getattr(raw_dialog, "read_inbox_max_id", 0) if raw_dialog else 0
            if read_inbox_max_id < 0:
                read_inbox_max_id = 0

            collected_for_dialog = 0
            raw_limit = max(dialog.unread_count * 3, 50)
            if limit_messages is not None:
                raw_limit = max(raw_limit, limit_messages * 3)

            async for message in client.iter_messages(
                dialog.entity,
                min_id=read_inbox_max_id,
                limit=raw_limit,
                reverse=True,
            ):
                if getattr(message, "out", False):
                    continue

                if message.service:
                    text = message.stringify()
                else:
                    text = message.message or "[no text content]"

                results.append(
                    UnreadMessage(
                        chat_title=dialog.title,
                        chat_id=dialog.id,
                        unread_count=dialog.unread_count,
                        message_id=message.id,
                        sender_id=message.sender_id,
                        date=message.date,
                        text=text,
                    )
                )

                collected_for_dialog += 1
                effective_limit = limit_messages if limit_messages is not None else dialog.unread_count
                if collected_for_dialog >= effective_limit:
                    break

        epoch = datetime.fromtimestamp(0, tz=timezone.utc)
        results.sort(key=lambda item: ((item.date or epoch), item.message_id))
        return results
    finally:
        await client.disconnect()
