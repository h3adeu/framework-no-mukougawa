import json

async def application(scope, receive, send):
    assert scope["type"] == "http"

    event = await receive()

    # イベントの中身を確認用に整形
    event_display = {
        "type": event.get("type"),
        "body_length": len(event.get("body", b"")),
        "body_preview": event.get("body", b"")[:200].decode("utf-8", errors="replace"),
        "more_body": event.get("more_body", False),
    }

    body = json.dumps(event_display, indent=2, ensure_ascii=False).encode("utf-8")

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [
            [b"content-type", b"application/json; charset=utf-8"],
            [b"content-length", str(len(body)).encode()],
        ],
    })
    await send({
        "type": "http.response.body",
        "body": body,
    })
