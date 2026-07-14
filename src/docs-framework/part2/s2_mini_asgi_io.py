"""ASGI の receive/send を直接使う最小 Request / Response。

本物の starlette/requests.py と starlette/responses.py の核心を
45 行程度で再現する。

「① 本文は receive イベントの列
 ② 一度消費したら再読み不可・body() はキャッシュ
 ③ Response は send 2 イベントの ASGI app」

streaming / 例外ラップ / 実 scope は含まない。
"""
from __future__ import annotations

from collections.abc import AsyncGenerator, Callable, Coroutine
from typing import Any


class MiniRequest:
    """receive() から http.request イベントを受け取るミニ Request。

    本物の Request.stream / body の核を抜き出したもの。
    """

    def __init__(self, receive: Callable[[], Coroutine[Any, Any, dict]]) -> None:
        self._receive = receive
        self._stream_consumed = False

    async def stream(self) -> AsyncGenerator[bytes, None]:
        if hasattr(self, "_body"):
            yield self._body
            yield b""
            return
        if self._stream_consumed:
            raise RuntimeError("Stream consumed")
        while not self._stream_consumed:
            message = await self._receive()
            if message["type"] == "http.request":
                body = message.get("body", b"")
                if not message.get("more_body", False):
                    self._stream_consumed = True
                if body:
                    yield body
        yield b""

    async def body(self) -> bytes:
        if not hasattr(self, "_body"):
            chunks: list[bytes] = []
            async for chunk in self.stream():
                chunks.append(chunk)
            self._body = b"".join(chunks)
        return self._body


class MiniResponse:
    """send() へ http.response.start と http.response.body の 2 イベントを送る ASGI app。

    本物の Response.__call__ の核を抜き出したもの。
    """

    def __init__(self, content: str | bytes, status: int = 200) -> None:
        self.body = content.encode() if isinstance(content, str) else content
        self.status = status

    async def __call__(
        self, send: Callable[[dict], Coroutine[Any, Any, None]]
    ) -> None:
        await send({
            "type": "http.response.start",
            "status": self.status,
            "headers": [(b"content-length", str(len(self.body)).encode())],
        })
        await send({"type": "http.response.body", "body": self.body})
