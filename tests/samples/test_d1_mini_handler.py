"""D1: MiniHandler の振る舞い検証（WSGIHandler 骨格の最小再現）。"""
from __future__ import annotations

from conftest import PART2, load_module, wsgi_call


def _load():
    return load_module(PART2 / "d1_mini_handler.py")


def _ok_view(request):
    return {"status": 200, "body": f"{request.method} {request.path}", "headers": []}


def test_setup_runs_once_at_init():
    mod = _load()
    handler = mod.MiniHandler(_ok_view)
    # __init__ で setup() 済み・チェーンも構築済み。
    assert handler.ready is True
    assert callable(handler.chain)
    assert handler.request_started_log == []  # まだリクエストは来ていない


def test_call_runs_request_lifecycle():
    mod = _load()
    handler = mod.MiniHandler(_ok_view)
    status, _headers, body = wsgi_call(handler, method="get", path="/items/")
    assert status == "200 OK"
    assert body == b"GET /items/"  # method は upper 化される
    # __call__ ごとに request_started フックが走る。
    assert handler.request_started_log == ["/items/"]


def test_middleware_chain_is_onion():
    mod = _load()
    order = []

    def outer(get_response):
        def inner(request):
            order.append("outer-in")
            resp = get_response(request)
            order.append("outer-out")
            return resp

        return inner

    def innermw(get_response):
        def inner(request):
            order.append("inner-in")
            resp = get_response(request)
            order.append("inner-out")
            return resp

        return inner

    def view(request):
        order.append("view")
        return {"status": 200, "body": b"ok"}

    handler = mod.MiniHandler(view, middleware=[outer, innermw])
    wsgi_call(handler, path="/")
    # 先頭ほど外側＝外→内→view→内→外の玉ねぎ。
    assert order == ["outer-in", "inner-in", "view", "inner-out", "outer-out"]


def test_file_wrapper_branch_used_when_server_provides_it():
    mod = _load()

    def file_view(request):
        return {"status": 200, "body": b"", "file_to_stream": object(), "block_size": 4096}

    handler = mod.MiniHandler(file_view)

    captured = {}

    def fake_wrapper(stream, block_size):
        captured["stream"] = stream
        captured["block_size"] = block_size
        return [b"FILE"]

    status, _headers, body = wsgi_call(
        handler, path="/dl", extra_environ={"wsgi.file_wrapper": fake_wrapper}
    )
    assert status == "200 OK"
    assert body == b"FILE"  # サーバ提供の file_wrapper に委譲された
    assert captured["block_size"] == 4096
