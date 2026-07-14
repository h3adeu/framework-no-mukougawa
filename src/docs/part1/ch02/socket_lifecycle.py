"""ソケット操作の各ステップ — bind / listen / accept / recv / send"""
import socket


def run_once() -> None:
    """bind から send まで順に実行する1リクエスト限りのサーバ。"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    # [bind]
    server.bind(("127.0.0.1", 8000))
    print("Bound to 127.0.0.1:8000")
    # [/bind]

    # [listen]
    server.listen(5)
    print("Listening...")
    # [/listen]

    # [accept]
    client_conn, client_addr = server.accept()
    print(f"Connection from {client_addr}")
    # [/accept]

    # [recv]
    data = client_conn.recv(4096)
    print(f"Received {len(data)} bytes")
    print(data.decode("utf-8"))
    # [/recv]

    # [send]
    response = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/plain\r\n"
        "Content-Length: 13\r\n"
        "\r\n"
        "Hello, World!"
    )
    client_conn.sendall(response.encode("utf-8"))
    # [/send]

    client_conn.close()
    server.close()


if __name__ == "__main__":
    run_once()
