import json
from helpers import read_body

async def send_json(send, data, status=200):
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [
            [b"content-type", b"application/json; charset=utf-8"],
            [b"content-length", str(len(body)).encode()],
        ],
    })
    await send({
        "type": "http.response.body",
        "body": body,
    })

async def send_error(send, status, message):
    await send_json(send, {"error": message}, status=status)

USERS = {
    1: {"id": 1, "name": "Taro Yamada", "email": "taro@example.com"},
    2: {"id": 2, "name": "Hanako Sato", "email": "hanako@example.com"},
}

async def application(scope, receive, send):
    if scope["type"] != "http":
        return

    method = scope["method"]
    path = scope["path"]

    if path == "/users" and method == "GET":
        await receive()
        await send_json(send, list(USERS.values()))

    elif path == "/users" and method == "POST":
        # ボディを完全に受信
        try:
            body = await read_body(receive, max_size=1 * 1024 * 1024)
        except ValueError as e:
            await send_error(send, 413, str(e))
            return

        # Content-Type の確認
        content_type = ""
        for name, value in scope.get("headers", []):
            if name == b"content-type":
                content_type = value.decode("latin-1")
                break

        if "application/json" not in content_type:
            await send_error(send, 400, "Content-Type must be application/json")
            return

        # JSON パース
        try:
            data = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            await send_error(send, 400, f"Invalid JSON: {e}")
            return

        # ユーザー作成
        new_id = max(USERS.keys()) + 1 if USERS else 1
        new_user = {
            "id": new_id,
            "name": data.get("name", ""),
            "email": data.get("email", ""),
        }
        USERS[new_id] = new_user
        await send_json(send, new_user, status=201)

    else:
        await receive()
        await send_error(send, 404, f"Not Found: {path}")
