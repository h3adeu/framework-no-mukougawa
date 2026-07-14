"""server_v3 を拡張し、POST ボディの受信と Content-Type に応じたパーサーの
切り替え（JSON / フォーム）に対応したサーバ。

server_v3.py との違い:
- receive_request がヘッダーに続けて Content-Length 分のボディを受信する。
- handle_request が body を受け取り、/users で JSON、/contact でフォーム
  （application/x-www-form-urlencoded）と JSON を Content-Type で振り分ける。
"""
import json
import socket
from urllib.parse import parse_qs, urlparse


REASON_PHRASES = {
    200: "OK",
    201: "Created",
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
    parsed = urlparse(full_path)
    path = parsed.path
    query_params = parse_qs(parsed.query)
    return path, query_params


def parse_headers(header_part):
    """ヘッダー部分を辞書に変換する（フィールド名は小文字に統一）"""
    headers = {}
    lines = header_part.split(b"\r\n")
    # 最初の行はリクエストラインなのでスキップ
    for line in lines[1:]:
        if b":" not in line:
            continue
        name, value = line.split(b":", 1)
        name = name.decode("utf-8").strip().lower()
        value = value.decode("utf-8").strip()
        headers[name] = value
    return headers


def receive_request(client_conn):
    """HTTPリクエストを受信し、ヘッダー部とボディを返す"""
    # ヘッダーの終端まで受信
    buffer = b""
    while b"\r\n\r\n" not in buffer:
        chunk = client_conn.recv(4096)
        if not chunk:
            return None, None
        buffer += chunk

    header_part, _, rest = buffer.partition(b"\r\n\r\n")

    # Content-Length があればボディを受信
    headers = parse_headers(header_part)
    content_length = int(headers.get("content-length", "0"))

    body = rest  # ヘッダー受信時にボディの一部も読んでいる可能性がある
    while len(body) < content_length:
        chunk = client_conn.recv(4096)
        if not chunk:
            break
        body += chunk

    return header_part, body[:content_length]


def handle_request(header_part, body):
    method, full_path = parse_request_line(header_part)
    path, query_params = parse_full_path(full_path)
    headers = parse_headers(header_part)

    if path == "/":
        if method == "GET":
            return make_response(200, "Welcome to the top page!")
        else:
            return make_response(405, f"Method {method} not allowed.")

    elif path == "/users":
        if method == "GET":
            return make_response(200, "User list would go here.")
        elif method == "POST":
            content_type = headers.get("content-type", "")
            if "application/json" not in content_type:
                return make_response(400, "Content-Type must be application/json.")
            try:
                data = json.loads(body.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                return make_response(400, f"Invalid JSON: {e}")

            name = data.get("name", "unknown")
            email = data.get("email", "unknown")
            return make_response(201, f"User created: name={name}, email={email}")
        else:
            return make_response(405, f"Method {method} not allowed.")

    elif path == "/contact":
        if method == "GET":
            html = (
                "<html><body>"
                "<h1>Contact</h1>"
                '<form method="POST" action="/contact">'
                '<label>Name: <input name="name"></label><br>'
                '<label>Message: <input name="message"></label><br>'
                '<button type="submit">Send</button>'
                "</form>"
                "</body></html>"
            )
            return make_response(200, html, content_type="text/html; charset=utf-8")
        elif method == "POST":
            content_type = headers.get("content-type", "")
            if "application/x-www-form-urlencoded" in content_type:
                form_data = parse_qs(body.decode("utf-8"))
                name = form_data.get("name", ["anonymous"])[0]
                message = form_data.get("message", ["(empty)"])[0]
                return make_response(200, f"Thank you, {name}! Your message: {message}")
            elif "application/json" in content_type:
                try:
                    data = json.loads(body.decode("utf-8"))
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    return make_response(400, f"Invalid JSON: {e}")
                name = data.get("name", "anonymous")
                message = data.get("message", "(empty)")
                return make_response(200, f"Thank you, {name}! Your message: {message}")
            else:
                return make_response(400, "Unsupported Content-Type.")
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
        header_part, body = receive_request(client_conn)
        if header_part is None:
            return
        response = handle_request(header_part, body)
        client_conn.sendall(response)
    finally:
        client_conn.close()
        server.close()


if __name__ == "__main__":
    start_server()
