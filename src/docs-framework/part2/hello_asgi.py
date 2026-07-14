async def application(scope, receive, send):
    assert scope["type"] == "http"

    # リクエストボディを受信（GETでも呼び出す必要がある）
    await receive()

    body = b"Hello, ASGI World!"

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [
            [b"content-type", b"text/plain; charset=utf-8"],
            [b"content-length", str(len(body)).encode()],
        ],
    })

    await send({
        "type": "http.response.body",
        "body": body,
    })
