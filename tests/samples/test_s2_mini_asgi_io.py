"""s2_mini_asgi_io.py の動作検証。

MiniRequest / MiniResponse が:
  ① 複数チャンクを連結して body() を返すこと
  ② body() の 2 回目はキャッシュを返すこと（receive は呼ばれない）
  ③ stream() を消費した後で再度 stream() を回すと RuntimeError になること
  ④ body() でキャッシュ後は stream() で再読みできること
  ⑤ MiniResponse.__call__ が start → body の順にイベントを送ること
"""
from __future__ import annotations

import asyncio
import pytest
from pathlib import Path
from conftest import PART2, load_module

m = load_module(PART2 / "s2_mini_asgi_io.py")
MiniRequest = m.MiniRequest
MiniResponse = m.MiniResponse


def _make_receive(chunks: list[bytes]) -> callable:
    """2 チャンク以上の http.request イベントを順に返す偽 receive。"""
    events = []
    for i, chunk in enumerate(chunks):
        more = i < len(chunks) - 1
        events.append({"type": "http.request", "body": chunk, "more_body": more})
    it = iter(events)

    async def receive():
        return next(it)

    return receive


def run(coro):
    return asyncio.run(coro)


class TestMiniRequest:
    def test_body_concatenates_chunks(self):
        receive = _make_receive([b"hel", b"lo"])
        req = MiniRequest(receive)
        assert run(req.body()) == b"hello"

    def test_body_cached_on_second_call(self):
        call_count = 0

        async def receive():
            nonlocal call_count
            call_count += 1
            return {"type": "http.request", "body": b"x", "more_body": False}

        req = MiniRequest(receive)
        run(req.body())
        run(req.body())
        assert call_count == 1

    def test_stream_raises_after_consumed(self):
        receive = _make_receive([b"data"])
        req = MiniRequest(receive)

        async def _consume_twice():
            async for _ in req.stream():
                pass
            async for _ in req.stream():
                pass

        with pytest.raises(RuntimeError, match="Stream consumed"):
            run(_consume_twice())

    def test_stream_rereadable_after_body_cache(self):
        receive = _make_receive([b"hi"])
        req = MiniRequest(receive)
        run(req.body())

        async def _reread():
            chunks = []
            async for chunk in req.stream():
                chunks.append(chunk)
            return b"".join(chunks)

        assert run(_reread()) == b"hi"


class TestMiniResponse:
    def test_sends_start_then_body(self):
        sent: list[dict] = []

        async def send(msg):
            sent.append(msg)

        resp = MiniResponse("hi", status=201)
        run(resp(send))

        assert len(sent) == 2
        assert sent[0]["type"] == "http.response.start"
        assert sent[0]["status"] == 201
        assert sent[1]["type"] == "http.response.body"
        assert sent[1]["body"] == b"hi"

    def test_content_length_header(self):
        sent: list[dict] = []

        async def send(msg):
            sent.append(msg)

        run(MiniResponse(b"hello")(send))
        headers = dict(sent[0]["headers"])
        assert headers[b"content-length"] == b"5"
