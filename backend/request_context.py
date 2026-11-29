"""HTTP method of the current request for fail-closed tutor read-only access.

A class shared with role ``tutor`` grants read-only visibility: the share counts
only while serving GET/HEAD. The method is published in a contextvar by an ASGI
middleware; outside a request (job, CLI, helpers called directly) the contextvar
is unset, so tutor shares never count (fail-closed).
"""
from contextvars import ContextVar

READ_ONLY_METHODS = frozenset({"GET", "HEAD"})
_request_method: ContextVar[str] = ContextVar("counselorbot_request_method", default="")


def set_request_method(method: str):
    return _request_method.set((method or "").upper())


def reset_request_method(token) -> None:
    _request_method.reset(token)


def is_read_only_request() -> bool:
    return _request_method.get() in READ_ONLY_METHODS


class RequestMethodMiddleware:
    """Pure ASGI middleware: the contextvar reaches async and threadpool endpoints."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        token = set_request_method(scope.get("method", ""))
        try:
            await self.app(scope, receive, send)
        finally:
            reset_request_method(token)
