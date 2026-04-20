from __future__ import annotations

import asyncio
import importlib
from collections import defaultdict
from collections.abc import Coroutine
from typing import Any, TypeVar

from .config import load_settings
from .telegram_client import SessionNotAuthorizedError, UnreadMessage, current_user_label, fetch_unread_messages, login_user

typer = importlib.import_module("typer")

app = typer.Typer(help="Simple Telegram CLI for user authorization and unread messages")

T = TypeVar("T")


def _run(coro: Coroutine[Any, Any, T]) -> T:
    return asyncio.run(coro)


def _telethon_error_message(exc: Exception) -> str:
    message = str(exc).strip()
    if message:
        return message
    return exc.__class__.__name__


@app.command()
def login(phone: str | None = typer.Option(None, help="Phone number in international format, e.g. +15551234567")) -> None:
    """Authorize a Telegram user and save the local session."""
    try:
        settings = load_settings()
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    resolved_phone = phone or typer.prompt("Telegram phone")
    try:
        created_new_session = _run(
            login_user(
                settings,
                resolved_phone,
                code_callback=lambda: typer.prompt("Login code"),
                password_callback=lambda: typer.prompt("2FA password", hide_input=True),
            )
        )
    except Exception as exc:
        typer.secho(f"Telegram login failed: {_telethon_error_message(exc)}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    user_label = _run(current_user_label(settings))
    if not user_label:
        raise typer.Exit(code=1)

    if created_new_session:
        typer.secho(f"Authorized as {user_label}", fg=typer.colors.GREEN)
    else:
        typer.secho(f"Session already authorized as {user_label}", fg=typer.colors.YELLOW)


@app.command()
def unread(
    limit_dialogs: int | None = typer.Option(None, min=1, help="Maximum number of chats to inspect"),
    limit_messages: int | None = typer.Option(None, min=1, help="Maximum number of unread messages per chat"),
) -> None:
    """Print unread messages without sending explicit read acknowledgements."""
    try:
        settings = load_settings()
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    try:
        messages = _run(
            fetch_unread_messages(
                settings,
                limit_dialogs=limit_dialogs,
                limit_messages=limit_messages,
            )
        )
    except SessionNotAuthorizedError as exc:
        typer.secho(str(exc), fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        typer.secho(f"Failed to fetch unread messages: {_telethon_error_message(exc)}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    if not messages:
        typer.secho("No unread messages found.", fg=typer.colors.GREEN)
        return

    grouped: defaultdict[tuple[int, str, int], list[UnreadMessage]] = defaultdict(list)
    for message in messages:
        grouped[(message.chat_id, message.chat_title, message.unread_count)].append(message)

    for (_, chat_title, unread_count), chat_messages in grouped.items():
        typer.secho(f"\n{chat_title} (unread: {unread_count})", fg=typer.colors.CYAN, bold=True)
        for message in chat_messages:
            timestamp = message.date.isoformat(sep=" ", timespec="seconds") if message.date else "unknown time"
            sender = f" sender={message.sender_id}" if message.sender_id is not None else ""
            typer.echo(f"- [{timestamp}] id={message.message_id}{sender}")
            typer.echo(f"  {message.text}")

    typer.secho(
        "\nMessages were fetched without calling any explicit read-acknowledgement method.",
        fg=typer.colors.YELLOW,
    )


if __name__ == "__main__":
    app()
