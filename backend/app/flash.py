"""One-shot messages shown on the next rendered page, stored in the signed session cookie."""

from typing import Literal, TypedDict

from starlette.requests import Request

FlashCategory = Literal["success", "error", "info"]

_SESSION_KEY = "_flashes"


class FlashMessage(TypedDict):
    category: FlashCategory
    message: str


def flash(request: Request, message: str, category: FlashCategory = "info") -> None:
    """Queue an already-translated message for the next page."""
    messages: list[FlashMessage] = request.session.setdefault(_SESSION_KEY, [])
    messages.append({"category": category, "message": message})


def get_flashed_messages(request: Request) -> list[FlashMessage]:
    """Return queued messages and clear them."""
    messages: list[FlashMessage] = request.session.pop(_SESSION_KEY, [])
    return messages
