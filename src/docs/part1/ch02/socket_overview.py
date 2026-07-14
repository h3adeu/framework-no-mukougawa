"""ソケット API の全体像 — サーバ側の操作シーケンス"""
import socket


def run_once() -> None:
    """1リクエストだけ受け付けて応答するサーバの骨格。"""
    # 1. ソケットを作る（電話機を用意する）
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # 2. アドレスとポートに紐づける（電話番号を取得する）
    server.bind(("127.0.0.1", 8000))

    # 3. 待ち受けを開始する（電話が鳴るのを待つ）
    server.listen()

    # 4. 接続を受け入れる（電話を取る）
    client_conn, client_addr = server.accept()

    # 5. データを受信する（相手の話を聞く）
    data = client_conn.recv(4096)

    # 6. データを送信する（こちらから話す）
    client_conn.sendall(b"HTTP/1.1 200 OK\r\n\r\nHello")

    # 7. 接続を閉じる（電話を切る）
    client_conn.close()
    server.close()


if __name__ == "__main__":
    run_once()
