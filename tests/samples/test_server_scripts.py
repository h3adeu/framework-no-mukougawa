"""常駐 / デモサーバスクリプトの統合検証（subprocess 起動 → TCP 接続 → 応答確認）。

すべて 127.0.0.1:8000 を使うため pytest の直列実行に依存する。
spawn_server は起動前に 8000 番が空くまで待ち、終了時にプロセスを確実に止める。
"""
from __future__ import annotations

from conftest import CH02, PART1, spawn_server, tcp_send_recv

GET_ROOT = b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"


def test_socket_overview():
    # 起動ログを出さない。さらに SO_REUSEADDR 未設定のため TIME_WAIT 解消を待つ
    with spawn_server(CH02 / "socket_overview.py", ready=None, strict_free=True):
        resp = tcp_send_recv(GET_ROOT)
    assert b"200 OK" in resp
    assert b"Hello" in resp


def test_socket_lifecycle():
    with spawn_server(CH02 / "socket_lifecycle.py", ready="Listening") as sp:
        resp = tcp_send_recv(GET_ROOT)
    assert b"200 OK" in resp
    assert b"Hello, World!" in resp
    assert "Connection from" in sp.text()


def test_accept_demo():
    with spawn_server(PART1 / "accept_demo.py", ready="Waiting for connection") as sp:
        tcp_send_recv(payload=b"", recv=False)
    assert "Connected by" in sp.text()
    assert "Done." in sp.text()


def test_recv_demo():
    with spawn_server(PART1 / "recv_demo.py", ready="Waiting for connection") as sp:
        tcp_send_recv(payload=b"PING-DATA\n", recv=False)
    out = sp.text()
    assert "Connected by" in out
    assert "PING-DATA" in out


def test_minimal_server():
    with spawn_server(PART1 / "minimal_server.py", ready="Serving on") as sp:
        resp = tcp_send_recv(GET_ROOT)
    assert b"200 OK" in resp
    assert b"Hello from raw socket!" in resp
    assert "GET /" in sp.text()  # 受信リクエストを表示する


def test_server_v1():
    with spawn_server(PART1 / "server_v1.py", ready="Serving on") as sp:
        resp = tcp_send_recv(GET_ROOT)
    assert b"200 OK" in resp
    assert b"Hello, World!" in resp
    assert "Request: GET /" in sp.text()


def test_server_v2_main():
    with spawn_server(PART1 / "server_v2.py", ready="Serving on"):
        resp = tcp_send_recv(GET_ROOT)
    assert b"200 OK" in resp
    assert b"Welcome to the top page!" in resp


def test_run_environ_dump():
    # serve_forever 型: cwd=part1 で起動し、応答確認後に terminate
    with spawn_server(PART1 / "run_environ_dump.py", ready="Serving on", cwd=PART1):
        resp = tcp_send_recv(GET_ROOT)
    assert b"REQUEST_METHOD" in resp
    assert b"PATH_INFO" in resp


def test_run_hello():
    with spawn_server(PART1 / "run_hello.py", ready="Serving on", cwd=PART1):
        resp = tcp_send_recv(GET_ROOT)
    assert b"Hello, WSGI World!" in resp


def test_app_bottle():
    with spawn_server(PART1 / "app.py", ready="Listening on"):
        root = tcp_send_recv(GET_ROOT)
        greet = tcp_send_recv(
            b"GET /greet/Taro HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
        )
    assert b"Hello, Bottle!" in root
    assert b"Hello, Taro!" in greet
