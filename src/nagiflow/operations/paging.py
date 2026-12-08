"""Lists read a page at a time."""

import base64
import json
from typing import Any

from pydantic import BaseModel

from nagiflow.api.problems import ProblemError

DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 1000


class Page[Item](BaseModel):
    items: list[Item]
    next_page_token: str | None = None


def encode_page_token(position: list[Any]) -> str:
    """A token that names the last record of a page by the values the list
    is ordered by."""
    text = json.dumps(position, separators=(",", ":"))
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


def decode_page_token(token: str, length: int) -> list[Any]:
    try:
        padded = token + "=" * (-len(token) % 4)
        position = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except ValueError:
        position = None
    if not isinstance(position, list) or len(position) != length:
        raise ProblemError(
            422,
            "invalid_request",
            "The request is not valid",
            "page_token is not one this list gave",
        )
    return position
