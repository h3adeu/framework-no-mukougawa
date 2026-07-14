import json

async def application(scope, receive, send):
    assert scope["type"] == "http"
    await receive()

    # headers はバイト列なので文字列に変換
    scope_display = {}
    for key, value in scope.items():
        if key == "headers":
            scope_display[key] = [
                [name.decode("latin-1"), val.decode("latin-1")]
                for name, val in value
            ]
        elif isinstance(value, bytes):
            scope_display[key] = value.decode("latin-1")
        else:
            scope_display[key] = repr(value)

    body = json.dumps(scope_display, indent=2, ensure_ascii=False).encode("utf-8")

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
