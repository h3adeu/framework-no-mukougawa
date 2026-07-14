"""本番品質のソケット処理 — 部分受信・タイムアウト・接続クローズ"""
import socket


# [recv-naive]
def recv_naive(client_conn: socket.socket) -> bytes:
    data = client_conn.recv(4096)
    return data
# [/recv-naive]


# [recv-timeout]
def recv_with_timeout(conn: socket.socket, timeout: float = 30.0) -> bytes:
    conn.settimeout(timeout)  # 30秒でタイムアウト
    try:
        data = conn.recv(4096)
    except TimeoutError:
        conn.close()
        return b""
    return data
# [/recv-timeout]


# [recv-close]
def recv_or_close(conn: socket.socket) -> bytes:
    data = conn.recv(4096)
    if not data:
        # クライアントが接続を閉じた
        conn.close()
        return b""
    return data
# [/recv-close]
