"""s3_mini_exception_layers.py の動作検証。

① MiniHTTPException(404) → 内層がハンドラで 404 レスポンスを生成すること
② ValueError → 内層を抜け、外層が 500 レスポンスを生成し例外を再 raise すること
③ 基底クラスにハンドラを登録すると派生例外が MRO 経由で捕まること
④ ハンドラ未登録の例外は内層を素通りして外層に届くこと
"""
from __future__ import annotations

import asyncio
import pytest
from pathlib import Path
from conftest import PART2, load_module

m = load_module(PART2 / "s3_mini_exception_layers.py")
MiniHTTPException = m.MiniHTTPException
lookup_handler = m.lookup_handler
inner_layer = m.inner_layer
outer_layer = m.outer_layer


def run(coro):
    return asyncio.run(coro)


def _http_handler(exc):
    return {"type": "http.response.start", "status": exc.status}


def _make_app(exc_to_raise):
    async def app(send):
        raise exc_to_raise
    return app


class TestLookupHandler:
    def test_exact_class_match(self):
        handlers = {ValueError: lambda e: "val"}
        exc = ValueError("x")
        assert lookup_handler(handlers, exc) is not None

    def test_base_class_catches_derived(self):
        handlers = {Exception: lambda e: "base"}
        exc = ValueError("x")
        assert lookup_handler(handlers, exc) is not None

    def test_no_match_returns_none(self):
        handlers = {KeyError: lambda e: "key"}
        exc = ValueError("x")
        assert lookup_handler(handlers, exc) is None

    def test_mro_order_most_specific_wins(self):
        class MyError(ValueError):
            pass

        specific = lambda e: "specific"
        base = lambda e: "base"
        handlers = {ValueError: base, MyError: specific}
        handler = lookup_handler(handlers, MyError())
        assert handler is specific


class TestInnerLayer:
    def test_http_exception_caught_by_status_handler(self):
        handlers = {404: _http_handler}
        sent: list[dict] = []

        async def go():
            await inner_layer(_make_app(MiniHTTPException(404)), handlers, sent)

        run(go())
        assert sent[0]["status"] == 404

    def test_value_error_without_handler_reraises(self):
        sent: list[dict] = []

        async def go():
            await inner_layer(_make_app(ValueError("boom")), {}, sent)

        with pytest.raises(ValueError, match="boom"):
            run(go())
        assert sent == []

    def test_mro_handler_catches_derived(self):
        class AppError(Exception):
            pass
        class SpecificError(AppError):
            pass

        handlers = {AppError: lambda e: {"type": "http.response.start", "status": 422}}
        sent: list[dict] = []

        async def go():
            await inner_layer(_make_app(SpecificError()), handlers, sent)

        run(go())
        assert sent[0]["status"] == 422


class TestOuterLayer:
    def test_unhandled_exception_produces_500_and_reraises(self):
        sent: list[dict] = []

        async def go():
            await outer_layer(_make_app(RuntimeError("crash")), sent)

        with pytest.raises(RuntimeError, match="crash"):
            run(go())
        assert sent[0]["status"] == 500

    def test_no_exception_no_500(self):
        sent: list[dict] = []

        async def app(send):
            send.append({"type": "http.response.start", "status": 200})

        run(outer_layer(app, sent))
        assert sent[0]["status"] == 200
