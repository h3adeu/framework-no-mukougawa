import socket


def start_server(host="127.0.0.1", port=8000):
    """1リクエストだけ処理して終了する最小のHTTPサーバ"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(5)
    print(f"Serving on http://{host}:{port}")

    # 接続を1つだけ受け入れる
    client_conn, client_addr = server.accept()
    print(f"Connection from {client_addr}")

    try:
        # ヘッダーの終端が見つかるまで受信を繰り返す
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = client_conn.recv(4096)
            if not chunk:
                print("Client disconnected before sending a complete request.")
                return
            buffer += chunk

        # 受信したリクエストを表示する
        header_part, _, _ = buffer.partition(b"\r\n\r\n")
        request_line = header_part.split(b"\r\n")[0].decode("utf-8")
        print(f"Request: {request_line}")

        # 固定のレスポンスを返す
        body = "Hello, World!"
        response = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(body.encode('utf-8'))}\r\n"
            "Connection: close\r\n"
            "\r\n"
            f"{body}"
        )
        client_conn.sendall(response.encode("utf-8"))
    finally:
        client_conn.close()
        server.close()
        print("Server stopped.")


if __name__ == "__main__":
    start_server()
