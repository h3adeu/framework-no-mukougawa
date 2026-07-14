"""s1_mini_router.py の動作検証。

検証項目:
- GET /items/42 → path_params={"id": 42}、endpoint が呼ばれ 200
- POST /items/42 (methods=["GET"]) → 405
- /nope → 404
- build_stack: reversed でリスト先頭が最外層（A→B→core→B→A の順）
"""
import asyncio
from pathlib import Path

from conftest import PART2, load_module

mod = load_module(PART2 / "s1_mini_router.py")
MiniRoute = mod.MiniRoute
MiniRouter = mod.MiniRouter
build_stack = mod.build_stack
Match = mod.Match


def run(coro):
    return asyncio.run(coro)


async def _dummy_receive():
    return {}


def _make_scope(path: str, method: str = "GET") -> dict:
    return {"path": path, "method": method}


def _collect_send():
    calls: list[dict] = []

    async def send(msg: dict) -> None:
        calls.append(msg)

    return send, calls


# ---------- Match 判定 ----------

def test_full_match_with_path_param():
    called = []

    async def ep(scope, receive, send):
        called.append(scope["path_params"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    router = MiniRouter([MiniRoute("/items/{id:int}", ep, ["GET"])])
    send, calls = _collect_send()

    run(router(_make_scope("/items/42"), _dummy_receive, send))

    assert called == [{"id": 42}]
    assert calls[0]["status"] == 200


def test_method_not_allowed_returns_405():
    async def ep(scope, receive, send):
        pass  # 呼ばれないはず

    router = MiniRouter([MiniRoute("/items/{id:int}", ep, ["GET"])])
    send, calls = _collect_send()

    run(router(_make_scope("/items/42", "POST"), _dummy_receive, send))

    assert calls[0]["status"] == 405
    assert b"Allow" in calls[1]["body"]


def test_not_found_returns_404():
    router = MiniRouter([MiniRoute("/items/{id:int}", None, ["GET"])])
    send, calls = _collect_send()

    run(router(_make_scope("/nope"), _dummy_receive, send))

    assert calls[0]["status"] == 404


# ---------- build_stack の順序 ----------

def test_build_stack_outer_to_inner():
    """reversed により middlewares[0] が最外層・[-1] が最内層になる。"""
    order: list[str] = []

    def make_mw(name: str):
        def mw(app):
            async def wrapped(scope, receive, send):
                order.append(f"{name}:in")
                await app(scope, receive, send)
                order.append(f"{name}:out")
            return wrapped
        return mw

    async def core(scope, receive, send):
        order.append("core")

    app = build_stack(core, [make_mw("A"), make_mw("B")])
    run(app({}, None, None))

    assert order == ["A:in", "B:in", "core", "B:out", "A:out"]


# ---------- mini_compile_path の型変換 ----------

def test_compile_path_int_convertor():
    route = MiniRoute("/users/{uid:int}", None, ["GET"])
    match, child = route.matches(_make_scope("/users/7"))
    assert match == Match.FULL
    assert child["path_params"] == {"uid": 7}
    assert isinstance(child["path_params"]["uid"], int)


def test_compile_path_str_convertor():
    route = MiniRoute("/users/{name}", None, ["GET"])
    match, child = route.matches(_make_scope("/users/alice"))
    assert match == Match.FULL
    assert child["path_params"] == {"name": "alice"}
