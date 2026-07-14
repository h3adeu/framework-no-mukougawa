import json
import time

app_state = {
    "db_pool": None,
    "cache": None,
    "start_time": None,
}


async def handle_lifespan(scope, receive, send):
    while True:
        event = await receive()

        if event["type"] == "lifespan.startup":
            try:
                app_state["db_pool"] = await create_db_pool()
                app_state["cache"] = await create_cache()
                app_state["start_time"] = time.time()
                await send({"type": "lifespan.startup.complete"})
            except Exception as e:
                await send({
                    "type": "lifespan.startup.failed",
                    "message": str(e),
                })
                return

        elif event["type"] == "lifespan.shutdown":
            if app_state["cache"]:
                await app_state["cache"].close()
            if app_state["db_pool"]:
                await app_state["db_pool"].close()
            await send({"type": "lifespan.shutdown.complete"})
            return


async def handle_http(scope, receive, send):
    method = scope["method"]
    path = scope["path"]

    if path == "/health" and method == "GET":
        await receive()
        uptime = time.time() - app_state["start_time"]
        data = {
            "status": "ok",
            "uptime_seconds": round(uptime, 1),
            "db_pool": app_state["db_pool"] is not None,
            "cache": app_state["cache"] is not None,
        }
        await send_json(send, data)

    elif path == "/users" and method == "GET":
        await receive()
        # lifespan で初期化した DB プールを使用
        users = await app_state["db_pool"].fetch("SELECT * FROM users")
        await send_json(send, users)

    else:
        await receive()
        await send_json(send, {"error": f"Not Found: {path}"}, status=404)


async def application(scope, receive, send):
    if scope["type"] == "lifespan":
        await handle_lifespan(scope, receive, send)
    elif scope["type"] == "http":
        await handle_http(scope, receive, send)
    elif scope["type"] == "websocket":
        # WebSocket ハンドラ（前節で実装）
        pass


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
    await send({"type": "http.response.body", "body": body})


# ダミー実装（前セクションと同じ）
class DummyPool:
    def __init__(self, name):
        self.name = name
    async def close(self):
        pass
    async def fetch(self, query):
        return [{"id": 1, "name": "Taro"}, {"id": 2, "name": "Hanako"}]

async def create_db_pool():
    import asyncio
    await asyncio.sleep(0.1)
    return DummyPool("database")

async def create_cache():
    import asyncio
    await asyncio.sleep(0.05)
    return DummyPool("cache")
