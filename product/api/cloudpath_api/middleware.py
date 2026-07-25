"""Bounded request-body ASGI middleware.

The body cap must hold against the *stream*, not only against the declared
`Content-Length`: a client can omit the header or send the body in many
`Transfer-Encoding: chunked` pieces, and a header-only check would pass an
unbounded body straight through to the route.

This middleware reads the request messages itself, counts every byte, and
answers 413 before the route runs as soon as the running total crosses the
limit. A body within the limit is replayed to FastAPI as a single
`http.request` message, so downstream code is unaffected.
"""

from __future__ import annotations

import json
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send


class BoundedBodyMiddleware:
    """Pure ASGI middleware: reject bodies larger than `max_bytes` with 413."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Fast path only: a declared length already over the limit is rejected
        # without reading the stream. An under-limit header proves nothing, so
        # the stream is still counted below.
        declared = _header(scope, b"content-length")
        if declared is not None:
            try:
                declared_length = int(declared)
            except ValueError:
                await self._respond(
                    send,
                    400,
                    {"detail": {"code": "invalid_content_length"}},
                )
                return
            if declared_length > self.max_bytes:
                await self._reject_too_large(send)
                return

        body = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                # Client went away mid-body; there is nothing to answer.
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_bytes:
                await self._reject_too_large(send)
                return
            more_body = message.get("more_body", False)

        replayed = False

        async def replay_receive() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False,
                }
            # FastAPI does not read past the first replayed message; if
            # anything does, fall through to the real channel.
            return await receive()

        await self.app(scope, replay_receive, send)

    async def _reject_too_large(self, send: Send) -> None:
        await self._respond(
            send,
            413,
            {"detail": {"code": "body_too_large", "limit": self.max_bytes}},
        )

    @staticmethod
    async def _respond(send: Send, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


def _header(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None
