"""Which requests came through Studio, for auth.py's handlers, which see no headers.

The Agent Server loads auth.py from its file path, as a second copy of the module, so the mark
lives here: both copies, and app.py, import this one by its package name.
"""

from contextvars import ContextVar

from starlette.types import ASGIApp, Receive, Scope, Send

STUDIO_SCHEME = (b"x-auth-scheme", b"langsmith")
"""The header that sends a request to LangSmith auth as Studio's."""

STUDIO_REQUEST: ContextVar[bool] = ContextVar("studio_request", default=False)
"""Whether this request came through Studio. Not a boundary: any workspace member can open
Studio, and so can send its header."""


class MarkStudioRequests:
    """Sets `STUDIO_REQUEST` per request. Plain ASGI, so the mark stays set while the response
    streams."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        studio = any(tuple(header) == STUDIO_SCHEME for header in scope["headers"])
        mark = STUDIO_REQUEST.set(studio)
        try:
            await self.app(scope, receive, send)
        finally:
            STUDIO_REQUEST.reset(mark)
