import json


async def read_body(receive, max_size=10 * 1024 * 1024):
    """
    リクエストボディを完全に読み取って返す。
    max_size を超えた場合は ValueError を送出する。
    """
    body = b""
    while True:
        event = await receive()
        chunk = event.get("body", b"")
        body += chunk
        if len(body) > max_size:
            raise ValueError(f"Request body exceeds limit: {max_size} bytes")
        if not event.get("more_body", False):
            break
    return body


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
