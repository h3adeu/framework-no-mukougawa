"""WSGI ミドルウェアの振る舞い検証（ダミーアプリをラップ）。"""
from __future__ import annotations

from conftest import PART1, load_module, wsgi_call


def make_dummy(status="200 OK", body=b"ok"):
    def app(environ, start_response):
        start_response(status, [("Content-Type", "text/plain; charset=utf-8")])
        return [body]

    return app


def make_boom():
    def app(environ, start_response):
        raise ValueError("kaboom")

    return app


def test_security_headers_middleware():
    mod = load_module(PART1 / "security_headers_middleware.py")
    app = mod.SecurityHeadersMiddleware(make_dummy())
    _status, headers, body = wsgi_call(app)
    header_map = dict(headers)
    assert header_map["X-Content-Type-Options"] == "nosniff"
    assert header_map["X-Frame-Options"] == "DENY"
    assert header_map["X-XSS-Protection"] == "1; mode=block"
    assert body == b"ok"


def test_logging_middleware(capsys):
    mod = load_module(PART1 / "logging_middleware.py")
    app = mod.LoggingMiddleware(make_dummy(status="201 Created"))
    status, _headers, body = wsgi_call(app, method="POST", path="/items")
    assert status == "201 Created"
    assert body == b"ok"
    err = capsys.readouterr().err
    assert "POST /items" in err
    assert "201 Created" in err


def test_environ_debug_middleware(capsys):
    mod = load_module(PART1 / "environ_debug_middleware.py")
    app = mod.EnvironDebugMiddleware(make_dummy())
    _status, _headers, body = wsgi_call(app, path="/dbg")
    assert body == b"ok"
    err = capsys.readouterr().err
    assert "environ dump" in err
    assert "PATH_INFO" in err


def test_error_handling_middleware_production(capsys):
    mod = load_module(PART1 / "error_handling_middleware.py")
    app = mod.ErrorHandlingMiddleware(make_boom(), debug=False)
    status, _headers, body = wsgi_call(app)
    assert status == "500 Internal Server Error"
    assert body == b"Internal Server Error"
    # スタックトレースは標準エラー出力にのみ出る（本文には漏らさない）
    assert "kaboom" in capsys.readouterr().err


def test_error_handling_middleware_debug():
    mod = load_module(PART1 / "error_handling_middleware.py")
    app = mod.ErrorHandlingMiddleware(make_boom(), debug=True)
    status, _headers, body = wsgi_call(app)
    assert status == "500 Internal Server Error"
    assert b"Traceback" in body
    assert b"kaboom" in body
