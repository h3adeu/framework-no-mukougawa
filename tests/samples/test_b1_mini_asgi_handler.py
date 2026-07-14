"""b1_mini_asgi_handler.py — scope→META 翻訳とコア共有の動作検証。"""
import asyncio

from conftest import PART2, load_module

m = load_module(PART2 / "b1_mini_asgi_handler.py")
scope_to_meta = m.scope_to_meta
read_body = m.read_body
MiniASGIHandler = m.MiniASGIHandler


# ---------------------------------------------------------------------------
# scope_to_meta — ASGI scope → WSGI META 変換
# ---------------------------------------------------------------------------


class TestScopeToMeta:
    def _scope(self, method="GET", path="/", qs=b"", headers=None):
        return {
            "type": "http",
            "method": method,
            "path": path,
            "query_string": qs,
            "headers": headers or [],
        }

    def test_request_method_uppercased(self):
        meta = scope_to_meta(self._scope(method="get"))
        assert meta["REQUEST_METHOD"] == "GET"

    def test_query_string_decoded(self):
        meta = scope_to_meta(self._scope(qs=b"foo=bar"))
        assert meta["QUERY_STRING"] == "foo=bar"

    def test_path_info(self):
        meta = scope_to_meta(self._scope(path="/users/42"))
        assert meta["PATH_INFO"] == "/users/42"

    def test_http_header_converted(self):
        headers = [(b"accept", b"application/json")]
        meta = scope_to_meta(self._scope(headers=headers))
        assert meta["HTTP_ACCEPT"] == "application/json"

    def test_hyphen_in_header_becomes_underscore(self):
        headers = [(b"x-request-id", b"abc123")]
        meta = scope_to_meta(self._scope(headers=headers))
        assert meta["HTTP_X_REQUEST_ID"] == "abc123"

    def test_content_type_mapped(self):
        headers = [(b"content-type", b"application/json")]
        meta = scope_to_meta(self._scope(headers=headers))
        assert meta["CONTENT_TYPE"] == "application/json"

    def test_content_length_mapped(self):
        headers = [(b"content-length", b"42")]
        meta = scope_to_meta(self._scope(headers=headers))
        assert meta["CONTENT_LENGTH"] == "42"

    def test_underscore_header_excluded(self):
        # 偽装防止: アンダースコアを含むヘッダは META に入らない
        headers = [(b"x_forwarded_for", b"1.2.3.4")]
        meta = scope_to_meta(self._scope(headers=headers))
        assert "HTTP_X_FORWARDED_FOR" not in meta


# ---------------------------------------------------------------------------
# read_body — ASGI イベントから本文を収集
# ---------------------------------------------------------------------------


class TestReadBody:
    def _make_receive(self, chunks):
        """チャンクリストを返す非同期 receive スタブ。"""
        events = []
        for i, chunk in enumerate(chunks):
            is_last = i == len(chunks) - 1
            events.append({"type": "http.request", "body": chunk, "more_body": not is_last})
        idx = 0

        async def receive():
            nonlocal idx
            msg = events[idx]
            idx += 1
            return msg

        return receive

    def test_single_chunk(self):
        receive = self._make_receive([b"hello"])
        body = asyncio.run(read_body(receive))
        assert body == b"hello"

    def test_multiple_chunks_joined(self):
        receive = self._make_receive([b"foo", b"bar", b"baz"])
        body = asyncio.run(read_body(receive))
        assert body == b"foobarbaz"

    def test_empty_body(self):
        receive = self._make_receive([b""])
        body = asyncio.run(read_body(receive))
        assert body == b""


# ---------------------------------------------------------------------------
# MiniASGIHandler — ASGI ハンドラと D1 の get_response の共有
# ---------------------------------------------------------------------------


class TestMiniASGIHandler:
    """D1 と同じ get_response を ASGI 経由で呼べることを検証する。"""

    def _get_response(self, request):
        """D1 の WSGI ハンドラと共有するコア: method と path をエコーする。"""
        method = request["META"]["REQUEST_METHOD"]
        path = request["META"]["PATH_INFO"]
        return {
            "status": 200,
            "headers": {"content-type": "text/plain"},
            "body": f"{method} {path}".encode(),
        }

    def _run(self, scope, body_chunks=None):
        """ASGI ハンドラを同期的に実行して (status, body) を返す。"""
        body_chunks = body_chunks or [b""]
        events = []
        for i, chunk in enumerate(body_chunks):
            is_last = i == len(body_chunks) - 1
            events.append({"type": "http.request", "body": chunk, "more_body": not is_last})
        recv_idx = 0

        async def receive():
            nonlocal recv_idx
            msg = events[recv_idx]
            recv_idx += 1
            return msg

        sent = []

        async def send(event):
            sent.append(event)

        handler = MiniASGIHandler(self._get_response)
        asyncio.run(handler(scope, receive, send))
        start = next(e for e in sent if e["type"] == "http.response.start")
        body_event = next(e for e in sent if e["type"] == "http.response.body")
        return start["status"], body_event["body"]

    def test_get_request(self):
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/hello",
            "query_string": b"",
            "headers": [],
        }
        status, body = self._run(scope)
        assert status == 200
        assert body == b"GET /hello"

    def test_post_request(self):
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/submit",
            "query_string": b"",
            "headers": [],
        }
        status, body = self._run(scope, body_chunks=[b"data"])
        assert status == 200
        assert body == b"POST /submit"

    def test_sends_two_events(self):
        """http.response.start + http.response.body の 2 イベントが送出される。"""
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "headers": [],
        }
        events = [{"type": "http.request", "body": b"", "more_body": False}]
        idx = 0

        async def receive():
            nonlocal idx
            msg = events[idx]
            idx += 1
            return msg

        sent = []

        async def send(event):
            sent.append(event)

        handler = MiniASGIHandler(self._get_response)
        asyncio.run(handler(scope, receive, send))
        types = [e["type"] for e in sent]
        assert "http.response.start" in types
        assert "http.response.body" in types

    def test_non_http_raises(self):
        """HTTP 以外の scope type は ValueError を送出する。"""
        scope = {"type": "websocket", "method": "GET", "path": "/", "query_string": b"", "headers": []}
        import pytest

        async def receive():
            return {}

        async def send(e):
            pass

        handler = MiniASGIHandler(self._get_response)
        with pytest.raises(ValueError, match="HTTP のみ対応"):
            asyncio.run(handler(scope, receive, send))
