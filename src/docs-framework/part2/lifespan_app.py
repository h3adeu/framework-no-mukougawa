import json
import time

# アプリケーション全体で共有する状態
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
                print("[lifespan] Starting up...")

                # データベース接続プールの初期化（シミュレーション）
                app_state["db_pool"] = await create_db_pool()
                print("[lifespan] Database pool initialized")

                # キャッシュの初期化（シミュレーション）
                app_state["cache"] = await create_cache()
                print("[lifespan] Cache initialized")

                # 起動時刻を記録
                app_state["start_time"] = time.time()

                await send({"type": "lifespan.startup.complete"})
                print("[lifespan] Startup complete — ready to accept requests")

            except Exception as e:
                print(f"[lifespan] Startup failed: {e}")
                await send({
                    "type": "lifespan.startup.failed",
                    "message": str(e),
                })
                return

        elif event["type"] == "lifespan.shutdown":
            print("[lifespan] Shutting down...")

            if app_state["cache"]:
                await app_state["cache"].close()
                print("[lifespan] Cache closed")

            if app_state["db_pool"]:
                await app_state["db_pool"].close()
                print("[lifespan] Database pool closed")

            await send({"type": "lifespan.shutdown.complete"})
            print("[lifespan] Shutdown complete")
            return


# シミュレーション用のダミークラス
class DummyPool:
    def __init__(self, name):
        self.name = name
        self.closed = False

    async def close(self):
        self.closed = True

    async def fetch(self, query):
        return [{"id": 1, "name": "Taro"}, {"id": 2, "name": "Hanako"}]


async def create_db_pool():
    import asyncio
    await asyncio.sleep(0.1)  # 接続確立のシミュレーション
    return DummyPool("database")


async def create_cache():
    import asyncio
    await asyncio.sleep(0.05)
    return DummyPool("cache")
