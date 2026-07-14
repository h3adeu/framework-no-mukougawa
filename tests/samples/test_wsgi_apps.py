"""WSGI アプリ callable の振る舞い検証（synthetic environ 呼び出し）。"""
from __future__ import annotations

import json

from conftest import APPENDIX, PART1, load_module, wsgi_call


def test_environ_dump():
    app = load_module(PART1 / "environ_dump.py").application
    status, _headers, body = wsgi_call(app, path="/")
    assert status == "200 OK"
    text = body.decode("utf-8")
    assert "REQUEST_METHOD" in text
    assert "PATH_INFO" in text


def test_hello_wsgi():
    app = load_module(PART1 / "hello_wsgi.py").application
    status, headers, body = wsgi_call(app)
    assert status == "200 OK"
    assert body == b"Hello, WSGI World!"
    assert ("Content-Length", str(len(body))) in headers


def test_routing_wsgi():
    app = load_module(PART1 / "routing_wsgi.py").application
    assert wsgi_call(app, path="/")[2] == b"Welcome to the top page!"
    assert wsgi_call(app, path="/greet", query="name=Taro")[2] == b"Hello, Taro!"
    assert wsgi_call(app, path="/greet")[2] == b"Hello, World!"
    assert wsgi_call(app, path="/about")[2] == b"This is a WSGI application."
    status, _h, body = wsgi_call(app, path="/missing")
    assert status == "404 Not Found"
    assert b"Not Found: /missing" in body


def test_routing_wsgi_v2():
    app = load_module(PART1 / "routing_wsgi_v2.py").application
    assert wsgi_call(app, path="/")[2] == b"Welcome to the top page!"
    assert wsgi_call(app, path="/greet", query="name=Hanako")[2] == b"Hello, Hanako!"
    assert wsgi_call(app, path="/about")[2] == b"This is a WSGI application."
    assert wsgi_call(app, path="/missing")[0] == "404 Not Found"


def test_json_wsgi():
    app = load_module(PART1 / "json_wsgi.py").application

    status, _h, body = wsgi_call(app, path="/users")
    assert status == "200 OK"
    assert len(json.loads(body)) == 3

    status, _h, body = wsgi_call(app, path="/users/1")
    assert status == "200 OK"
    assert json.loads(body)["name"] == "Taro Yamada"

    assert wsgi_call(app, path="/users/999")[0] == "404 Not Found"
    assert wsgi_call(app, path="/users/abc")[0] == "400 Bad Request"

    payload = json.dumps({"name": "New User", "email": "new@example.com"}).encode("utf-8")
    status, _h, body = wsgi_call(app, method="POST", path="/users", body=payload)
    assert status == "201 Created"
    created = json.loads(body)
    assert created["id"] == 4
    assert created["name"] == "New User"

    assert wsgi_call(app, method="POST", path="/users", body=b"not json")[0] == "400 Bad Request"
    assert wsgi_call(app, path="/nope")[0] == "404 Not Found"


def test_app_hello():
    app = load_module(APPENDIX / "app_hello.py").application
    status, _h, body = wsgi_call(app)
    assert status == "200 OK"
    assert body == b"Hello, WSGI World!\n"


def test_app_echo():
    app = load_module(APPENDIX / "app_echo.py").application
    status, _h, body = wsgi_call(app, method="POST", path="/foo", query="x=1")
    assert status == "200 OK"
    assert b"Method: POST" in body
    assert b"Path: /foo" in body
    assert b"Query: x=1" in body


def test_app_json():
    app = load_module(APPENDIX / "app_json.py").application

    status, _h, body = wsgi_call(app, path="/api/items")
    assert status == "200 OK"
    assert len(json.loads(body)["items"]) == 3

    # price <= 2500 にマッチするのは "Python 入門" (2400) のみ
    _s, _h, body = wsgi_call(app, path="/api/items", query="max_price=2500")
    assert len(json.loads(body)["items"]) == 1

    assert wsgi_call(app, path="/api/items", query="max_price=abc")[0] == "400 Bad Request"

    _s, _h, body = wsgi_call(app, path="/api/items/2")
    assert json.loads(body)["name"] == "FastAPI 本"

    assert wsgi_call(app, path="/api/items/999")[0] == "404 Not Found"
    assert wsgi_call(app, path="/api/items/abc")[0] == "400 Bad Request"
    assert wsgi_call(app, path="/other")[0] == "404 Not Found"


def test_app_middleware():
    app = load_module(APPENDIX / "app_middleware.py").application
    status, headers, body = wsgi_call(app, path="/api/health")
    assert status == "200 OK"
    assert json.loads(body)["status"] == "ok"
    header_map = dict(headers)
    assert header_map["X-Content-Type-Options"] == "nosniff"
    assert header_map["X-Frame-Options"] == "DENY"
    assert header_map["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert wsgi_call(app, path="/missing")[0] == "404 Not Found"
