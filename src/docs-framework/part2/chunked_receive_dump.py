import json

async def application(scope, receive, send):
    assert scope["type"] == "http"

    chunks = []
    chunk_count = 0

    while True:
        event = await receive()
        chunk = event.get("body", b"")
        more = event.get("more_body", False)
        chunk_count += 1
        chunks.append({
            "chunk_number": chunk_count,
            "chunk_size": len(chunk),
            "more_body": more,
        })
        if not more:
            break

    result = {
        "total_chunks": chunk_count,
        "total_bytes": sum(c["chunk_size"] for c in chunks),
        "chunks": chunks,
    }

    body = json.dumps(result, indent=2).encode("utf-8")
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
