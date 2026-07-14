"""ch02 のソケット受信ヘルパを socket.socketpair() で検証。"""
from __future__ import annotations

import socket

from conftest import CH02, load_module


def test_recv_loop_headers_and_body():
    m = load_module(CH02 / "recv_loop.py")
    sender, receiver = socket.socketpair()
    try:
        body = b'{"name":"Taro"}'
        request = (
            b"POST /users HTTP/1.1\r\nHost: example.com\r\n"
            b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body
        )
        sender.sendall(request)
        sender.close()  # EOF を送り recv ループを確実に終わらせる

        header_part, body_part = m.recv_headers(receiver)
        assert header_part.startswith(b"POST /users HTTP/1.1")

        full_body = m.recv_body(receiver, header_part, body_part)
        assert full_body == body
    finally:
        receiver.close()


def test_recv_naive():
    m = load_module(CH02 / "socket_robustness.py")
    sender, receiver = socket.socketpair()
    try:
        sender.sendall(b"hello")
        sender.close()
        assert m.recv_naive(receiver) == b"hello"
    finally:
        receiver.close()


def test_recv_or_close_on_disconnect():
    m = load_module(CH02 / "socket_robustness.py")
    sender, receiver = socket.socketpair()
    sender.close()  # 相手が即切断 → recv は b"" を返す
    assert m.recv_or_close(receiver) == b""


def test_recv_with_timeout():
    m = load_module(CH02 / "socket_robustness.py")
    sender, receiver = socket.socketpair()
    try:
        # データを送らない → タイムアウトして b"" を返す
        assert m.recv_with_timeout(receiver, timeout=0.2) == b""
    finally:
        sender.close()
