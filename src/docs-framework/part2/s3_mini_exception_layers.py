"""例外の二層（内層 ExceptionMiddleware ＋ 外層 ServerErrorMiddleware）の最小再現。

本物の starlette/_exception_handler.py と starlette/middleware/errors.py の核を
50 行程度で再現する。

「① 処理済みは内層・未捕捉は外層
 ② ハンドラは MRO で探す
 ③ 外層は 500 を返した後も例外を再 raise」

debug traceback・response_started ガード・実 ASGI scope は含まない。
"""
from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any


# ---- ミニ HTTP 例外 ----

class MiniHTTPException(Exception):
    def __init__(self, status: int, detail: str = "") -> None:
        self.status = status
        self.detail = detail


# ---- ハンドラ探索（本物の _lookup_exception_handler の核） ----

def lookup_handler(
    handlers: dict[type, Callable],
    exc: Exception,
) -> Callable | None:
    """type(exc).__mro__ を辿って最初に一致した登録ハンドラを返す。"""
    for cls in type(exc).__mro__:
        if cls in handlers:
            return handlers[cls]
    return None


# ---- 内層（本物の wrap_app_handling_exceptions の核） ----

async def inner_layer(
    app: Callable[..., Coroutine[Any, Any, None]],
    handlers: dict[type, Callable],
    send: list[dict],
) -> None:
    """処理済み例外をハンドラでレスポンスに変換し、無ければ再 raise する。"""
    try:
        await app(send)
    except Exception as exc:
        handler = None
        if isinstance(exc, MiniHTTPException):
            handler = handlers.get(exc.status)         # ステータスコード別（簡略）
        if handler is None:
            handler = lookup_handler(handlers, exc)     # MRO 探索
        if handler is None:
            raise
        send.append(handler(exc))                       # ハンドラ → レスポンス dict


# ---- 外層（本物の ServerErrorMiddleware.__call__ の核） ----

async def outer_layer(
    app: Callable[..., Coroutine[Any, Any, None]],
    send: list[dict],
) -> None:
    """未捕捉例外を 500 に変換し、ログ用に再 raise する。"""
    try:
        await app(send)
    except Exception as exc:
        send.append({"type": "http.response.start", "status": 500})
        raise
