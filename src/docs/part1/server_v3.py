"""server_v2 のルーティングを拡張し、HTTP メソッドの分岐とクエリ文字列の
読み取りに対応したサーバ。

server_v2.py との違い:
- handle_request がパスに加えて HTTP メソッドを見て分岐し、許可しない
  メソッドには 405 Method Not Allowed を返す。
- urllib.parse でクエリ文字列を解析し、/greet・/search で利用する。
"""
import socket
from urllib.parse import parse_qs, urlparse


REASON_PHRASES = {
    200: "OK",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    500: "Internal Server Error",
}


def build_status_line(status_code):
    reason = REASON_PHRASES.get(status_code, "Unknown")
    return f"HTTP/1.1 {status_code} {reason}\r\n"


def build_headers(headers):
    header_lines = ""
    for name, value in headers:
        header_lines += f"{name}: {value}\r\n"
    return header_lines


def build_response(status_code, headers, body_bytes=b""):
    response = build_status_line(status_code)
    response += build_headers(headers)
    response += "\r\n"
    return response.encode("utf-8") + body_bytes


def make_response(status_code, body_text, content_type="text/plain; charset=utf-8"):
    body_bytes = body_text.encode("utf-8")
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body_bytes))),
        ("Connection", "close"),
    ]
    return build_response(status_code, headers, body_bytes)


def parse_request_line(header_part):
    first_line = header_part.split(b"\r\n")[0].decode("utf-8")
    parts = first_line.split(" ")
    method = parts[0]
    full_path = parts[1]
    return method, full_path


def parse_full_path(full_path):
    """パスとクエリパラメータを解析する"""
    parsed = urlparse(full_path)
    path = parsed.path
    query_params = parse_qs(parsed.query)
    return path, query_params


def handle_request(header_part):
    method, full_path = parse_request_line(header_part)
    path, query_params = parse_full_path(full_path)

    if path == "/":
        if method == "GET":
            return make_response(200, "Welcome to the top page!")
        else:
            return make_response(405, f"Method {method} not allowed.")

    elif path == "/echo":
        if method == "GET":
            return make_response(200, "Send a POST request to echo your message.")
        elif method == "POST":
            return make_response(200, "POST received (body parsing is next!).")
        else:
            return make_response(405, f"Method {method} not allowed.")

    elif path == "/greet":
        if method == "GET":
            name = query_params.get("name", ["World"])[0]
            return make_response(200, f"Hello, {name}!")
        else:
            return make_response(405, f"Method {method} not allowed.")

    elif path == "/search":
        if method == "GET":
            q = query_params.get("q", [""])[0]
            page = query_params.get("page", ["1"])[0]
            return make_response(200, f"Searching for '{q}' (page {page})")
        else:
            return make_response(405, f"Method {method} not allowed.")

    else:
        return make_response(404, f"Not Found: {path}")


def start_server(host="127.0.0.1", port=8000):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(5)
    print(f"Serving on http://{host}:{port}")

    client_conn, client_addr = server.accept()
    try:
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = client_conn.recv(4096)
            if not chunk:
                return
            buffer += chunk

        header_part, _, _ = buffer.partition(b"\r\n\r\n")
        response = handle_request(header_part)
        client_conn.sendall(response)
    finally:
        client_conn.close()
        server.close()


if __name__ == "__main__":
    start_server()
