"""HTTP メッセージを正しく受信する — ヘッダー終端の検出とボディの読み込み"""
import socket


def recv_headers(conn: socket.socket) -> tuple[bytes, bytes]:
    """ヘッダー終端 (\\r\\n\\r\\n) まで受信し、(ヘッダー部, 余剰バイト) を返す。"""
    # [recv-headers]
    buffer = b""
    while b"\r\n\r\n" not in buffer:
        chunk = conn.recv(4096)
        if not chunk:
            break  # クライアントが接続を閉じた
        buffer += chunk

    header_part, _, body_part = buffer.partition(b"\r\n\r\n")
    # [/recv-headers]
    return header_part, body_part


def recv_body(conn: socket.socket, header_part: bytes, body_part: bytes) -> bytes:
    """Content-Length に従ってボディ全体を受信する。"""
    # [recv-body]
    content_length = 0
    for line in header_part.decode("utf-8").split("\r\n"):
        if line.lower().startswith("content-length:"):
            content_length = int(line.split(":", 1)[1].strip())
            break

    body = body_part
    while len(body) < content_length:
        chunk = conn.recv(4096)
        if not chunk:
            break
        body += chunk
    # [/recv-body]
    return body
