import json
import logging
import logging.handlers
from typing import Any

from app.core.config import get_config


SENSITIVE_FIELDS = {
    "password",
    "password_hash",
    "hashed_password",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
}


class Logg:
    """Small rotating file logger used across the backend."""

    def __init__(self):
        self.log = self.getloghandle()

    def getloghandle(self):
        config = get_config()
        config.log_file.parent.mkdir(parents=True, exist_ok=True)

        handler = logging.handlers.RotatingFileHandler(
            config.log_file,
            mode="a",
            maxBytes=config.log_max_bytes,
            backupCount=config.log_backup_count,
            encoding="utf-8",
        )
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "SpotlessSolutions: %(asctime)s %(levelname)s %(message)s"
        )
        handler.setFormatter(formatter)

        lgr = logging.getLogger("spotless.app.log")
        if not lgr.handlers:
            lgr.addHandler(handler)
        lgr.setLevel(logging.INFO)
        lgr.propagate = False
        return lgr


logger = Logg().log


def mask_sensitive_data(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "***" if key.lower() in SENSITIVE_FIELDS else mask_sensitive_data(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [mask_sensitive_data(item) for item in value]
    return value


def format_payload(payload: bytes, content_type: str) -> str:
    if not payload:
        return "None"

    if "multipart/form-data" in content_type:
        return "<multipart/form-data omitted>"

    if "application/json" in content_type:
        try:
            data = json.loads(payload.decode("utf-8"))
            return json.dumps(mask_sensitive_data(data), default=str)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return "<invalid json payload>"

    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return "<binary payload omitted>"

    return text[:2000]
