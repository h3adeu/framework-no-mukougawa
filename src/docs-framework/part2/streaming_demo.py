import asyncio

async def application(scope, receive, send):
    assert scope["type"] == "http"
    await receive()

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [
            [b"content-type", b"text/plain; charset=utf-8"],
            # Content-Length を設定しない → chunked encoding が使われる
        ],
    })

    for i in range(5):
        chunk = f"Chunk {i}: Hello from ASGI streaming!\n".encode("utf-8")
        await send({
            "type": "http.response.body",
            "body": chunk,
            "more_body": True,
        })
        await asyncio.sleep(1)

    await send({
        "type": "http.response.body",
        "body": b"Stream complete.\n",
        "more_body": False,
    })
