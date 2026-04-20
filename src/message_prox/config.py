from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_session_path() -> Path:
    return Path.home() / ".local" / "state" / "message-prox" / "user"


@dataclass(frozen=True)
class Settings:
    api_id: int
    api_hash: str
    session_path: Path


def load_settings() -> Settings:
    api_id_raw = os.getenv("TG_API_ID")
    api_hash = os.getenv("TG_API_HASH")
    session_path_raw = os.getenv("TG_SESSION_PATH")

    if not api_id_raw:
        raise ValueError("TG_API_ID is required")

    if not api_hash:
        raise ValueError("TG_API_HASH is required")

    try:
        api_id = int(api_id_raw)
    except ValueError as exc:
        raise ValueError("TG_API_ID must be an integer") from exc

    session_path = Path(session_path_raw).expanduser() if session_path_raw else _default_session_path()
    session_path.parent.mkdir(parents=True, exist_ok=True)

    return Settings(api_id=api_id, api_hash=api_hash, session_path=session_path)
