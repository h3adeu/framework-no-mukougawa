"""server_v2.py の純粋関数（レスポンス組み立て・ルーティング）のユニット検証。"""
from __future__ import annotations

from conftest import PART1, load_module


def test_server_v2_pure_functions():
    m = load_module(PART1 / "server_v2.py")

    assert m.build_status_line(200) == "HTTP/1.1 200 OK\r\n"
    assert m.build_status_line(404) == "HTTP/1.1 404 Not Found\r\n"
    assert m.build_status_line(999).startswith("HTTP/1.1 999 Unknown")

    assert m.get_path("/about?x=1") == "/about"
    assert m.get_path("/about") == "/about"

    assert m.parse_request_line(b"GET /hello?a=1 HTTP/1.1\r\nHost: x") == ("GET", "/hello?a=1")

    response = m.make_response(200, "hi")
    assert response.endswith(b"hi")
    assert b"Content-Length: 2" in response


def test_server_v2_routing():
    m = load_module(PART1 / "server_v2.py")

    top = m.handle_request(b"GET / HTTP/1.1\r\n")
    assert b"200 OK" in top
    assert b"Welcome to the top page!" in top

    about = m.handle_request(b"GET /about HTTP/1.1\r\n")
    assert b"This is a minimal HTTP server." in about

    hello = m.handle_request(b"GET /hello HTTP/1.1\r\n")
    assert b"text/html" in hello
    assert b"<h1>Hello!</h1>" in hello

    missing = m.handle_request(b"GET /missing HTTP/1.1\r\n")
    assert b"404 Not Found" in missing
    assert b"Not Found: /missing" in missing
