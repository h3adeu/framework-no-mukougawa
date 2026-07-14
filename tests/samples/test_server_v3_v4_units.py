"""server_v3.py（メソッド分岐＋クエリ）と server_v4.py（POST ボディ＋JSON＋
フォーム）の純粋関数・ルーティングのユニット検証。

ch03「まずは 1 リクエストだけ処理するサーバを作る」の後半で段階的に拡張する
handle_request を、実体化したソースに対して外部からの振る舞いで検証する。
"""
from __future__ import annotations

import json

from conftest import PART1, load_module


class _FakeConn:
    """receive_request 用の最小 socket スタブ。recv() で順にチャンクを返す。"""

    def __init__(self, chunks):
        self._chunks = list(chunks)

    def recv(self, _bufsize):
        if self._chunks:
            return self._chunks.pop(0)
        return b""


def test_server_v3_method_branching():
    m = load_module(PART1 / "server_v3.py")

    top = m.handle_request(b"GET / HTTP/1.1\r\n")
    assert b"200 OK" in top
    assert b"Welcome to the top page!" in top

    # 許可しないメソッドは 405
    post_top = m.handle_request(b"POST / HTTP/1.1\r\n")
    assert b"405 Method Not Allowed" in post_top
    assert b"Method POST not allowed." in post_top

    echo_get = m.handle_request(b"GET /echo HTTP/1.1\r\n")
    assert b"Send a POST request" in echo_get
    echo_post = m.handle_request(b"POST /echo HTTP/1.1\r\n")
    assert b"POST received" in echo_post
    echo_delete = m.handle_request(b"DELETE /echo HTTP/1.1\r\n")
    assert b"405 Method Not Allowed" in echo_delete


def test_server_v3_query_string():
    m = load_module(PART1 / "server_v3.py")

    # parse_full_path がパスとクエリを分離する
    path, params = m.parse_full_path("/search?q=python&page=2")
    assert path == "/search"
    assert params == {"q": ["python"], "page": ["2"]}

    greet = m.handle_request(b"GET /greet?name=Taro HTTP/1.1\r\n")
    assert b"Hello, Taro!" in greet
    greet_default = m.handle_request(b"GET /greet HTTP/1.1\r\n")
    assert b"Hello, World!" in greet_default

    search = m.handle_request(b"GET /search?q=python&page=3 HTTP/1.1\r\n")
    assert b"Searching for 'python' (page 3)" in search

    missing = m.handle_request(b"GET /missing HTTP/1.1\r\n")
    assert b"404 Not Found" in missing


def test_server_v4_parse_headers_and_receive_request():
    m = load_module(PART1 / "server_v4.py")

    header_part = (
        b"POST /users HTTP/1.1\r\nHost: x\r\n"
        b"Content-Type: application/json\r\nContent-Length: 13"
    )
    headers = m.parse_headers(header_part)
    assert headers["content-type"] == "application/json"
    assert headers["content-length"] == "13"

    # ヘッダー受信時にボディ一部を読んでも Content-Length 分を正確に切り出す
    fake = _FakeConn(
        [
            b"POST /users HTTP/1.1\r\nContent-Length: 5\r\n\r\nhel",
            b"lo+EXTRA",
        ]
    )
    _, body = m.receive_request(fake)
    assert body == b"hello"


def test_server_v4_json_endpoint():
    m = load_module(PART1 / "server_v4.py")

    header = b"POST /users HTTP/1.1\r\nContent-Type: application/json"
    body = json.dumps({"name": "Taro", "email": "taro@example.com"}).encode("utf-8")
    created = m.handle_request(header, body)
    assert b"201 Created" in created
    assert b"User created: name=Taro, email=taro@example.com" in created

    # Content-Type 不一致は 400
    bad_ct = m.handle_request(b"POST /users HTTP/1.1\r\nContent-Type: text/plain", b"{}")
    assert b"400 Bad Request" in bad_ct
    assert b"Content-Type must be application/json." in bad_ct

    # 不正な JSON は 400
    bad_json = m.handle_request(
        b"POST /users HTTP/1.1\r\nContent-Type: application/json", b"{not json"
    )
    assert b"400 Bad Request" in bad_json
    assert b"Invalid JSON" in bad_json

    # GET /users は一覧プレースホルダ
    listing = m.handle_request(b"GET /users HTTP/1.1\r\n", b"")
    assert b"User list would go here." in listing


def test_server_v4_form_endpoint():
    m = load_module(PART1 / "server_v4.py")

    form_html = m.handle_request(b"GET /contact HTTP/1.1\r\n", b"")
    assert b"text/html" in form_html
    assert b"<h1>Contact</h1>" in form_html

    urlencoded = m.handle_request(
        b"POST /contact HTTP/1.1\r\nContent-Type: application/x-www-form-urlencoded",
        b"name=Taro&message=Hello",
    )
    assert b"Thank you, Taro! Your message: Hello" in urlencoded

    as_json = m.handle_request(
        b"POST /contact HTTP/1.1\r\nContent-Type: application/json",
        json.dumps({"name": "Hanako", "message": "Hi"}).encode("utf-8"),
    )
    assert b"Thank you, Hanako! Your message: Hi" in as_json

    unsupported = m.handle_request(
        b"POST /contact HTTP/1.1\r\nContent-Type: text/plain", b"x"
    )
    assert b"400 Bad Request" in unsupported
    assert b"Unsupported Content-Type." in unsupported
