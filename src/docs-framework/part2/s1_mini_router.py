"""Match 判定と reversed スタックを持つミニ ASGI ルータ。

本物の Route.matches / Router.app / build_middleware_stack の核を
50〜60 行で再現し、「① パス一致＋メソッド不一致＝405
② 全不一致＝404  ③ reversed で外→内のスタック」を体感する。
"""
from __future__ import annotations

import re
from enum import Enum
from typing import Any, Callable


class Match(Enum):
    NONE = 0
    PARTIAL = 1
    FULL = 2


_CONVERTOR = {"str": (r"[^/]+", str), "int": (r"[0-9]+", int)}


def mini_compile_path(path: str) -> tuple[re.Pattern[str], dict[str, type]]:
    """'/items/{id:int}' → (正規表現, {"id": int}) の最小版。

    本物の compile_path は format 文字列・Convertor オブジェクトも返すが、
    ここでは型変換関数（str/int）だけを持つ。
    """
    regex = "^"
    convertors: dict[str, type] = {}
    idx = 0
    for m in re.finditer(r"\{(\w+)(?::(\w+))?\}", path):
        name, typ = m.group(1), m.group(2) or "str"
        pat, conv = _CONVERTOR[typ]
        regex += re.escape(path[idx : m.start()])
        regex += f"(?P<{name}>{pat})"
        convertors[name] = conv
        idx = m.end()
    regex += re.escape(path[idx:]) + "$"
    return re.compile(regex), convertors


async def _text_response(send: Any, status: int, body: str) -> None:
    await send({"type": "http.response.start", "status": status, "headers": []})
    await send({"type": "http.response.body", "body": body.encode()})


class MiniRoute:
    """本物の Route の核心部分（matches だけ）を抜き出したクラス。"""

    def __init__(self, path: str, endpoint: Callable, methods: list[str] | None = None):
        self.endpoint = endpoint
        self.methods = {m.upper() for m in methods} if methods else None
        self.regex, self.convertors = mini_compile_path(path)

    def matches(self, scope: dict) -> tuple[Match, dict]:
        """本物の Route.matches の動作を再現する。

        パス一致 + メソッド不一致 → PARTIAL（405 の材料）
        パス一致 + メソッド一致  → FULL
        パス不一致               → NONE
        """
        m = self.regex.match(scope.get("path", ""))
        if not m:
            return Match.NONE, {}
        path_params = {k: self.convertors[k](v) for k, v in m.groupdict().items()}
        child = {"path_params": path_params, "endpoint": self.endpoint}
        if self.methods and scope.get("method") not in self.methods:
            return Match.PARTIAL, child
        return Match.FULL, child


class MiniRouter:
    """本物の Router.app のルート走査・405/404 分岐を再現するクラス。"""

    def __init__(self, routes: list[MiniRoute]):
        self.routes = routes

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        partial: MiniRoute | None = None
        for route in self.routes:
            match, child = route.matches(scope)
            if match == Match.FULL:
                scope.update(child)
                await route.endpoint(scope, receive, send)
                return
            if match == Match.PARTIAL and partial is None:
                partial = route
        if partial is not None:
            allow = ", ".join(sorted(partial.methods or []))
            await _text_response(send, 405, f"Method Not Allowed (Allow: {allow})")
            return
        await _text_response(send, 404, "Not Found")


def build_stack(app: Callable, middlewares: list[Callable]) -> Callable:
    """本物の build_middleware_stack の核: reversed でラップして外→内の順に積む。

    middlewares[0] が最外層、middlewares[-1] が最内層になる。
    """
    for mw in reversed(middlewares):
        app = mw(app)
    return app
