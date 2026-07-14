import json
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)


# ---- アプリケーション本体 ----

def app(environ, start_response):
    path = environ["PATH_INFO"]
    if path == "/api/health":
        body = json.dumps({"status": "ok"}).encode("utf-8")
        start_response("200 OK", [
            ("Content-Type", "application/json"),
            ("Content-Length", str(len(body))),
        ])
        return [body]

    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"Not Found\n"]


# ---- ミドルウェア 1: リクエストログ ----

class RequestLoggingMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        start = time.time()
        method = environ["REQUEST_METHOD"]
        path = environ["PATH_INFO"]

        captured_status = [None]

        def custom_start_response(status, headers, exc_info=None):
            captured_status[0] = status
            return start_response(status, headers, exc_info)

        response = self.app(environ, custom_start_response)
        duration = time.time() - start
        logger.info(f'{method} {path} {captured_status[0]} {duration:.4f}s')
        return response


# ---- ミドルウェア 2: セキュリティヘッダ付与 ----

class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        def custom_start_response(status, headers, exc_info=None):
            headers.append(("X-Content-Type-Options", "nosniff"))
            headers.append(("X-Frame-Options", "DENY"))
            headers.append(("Referrer-Policy", "strict-origin-when-cross-origin"))
            return start_response(status, headers, exc_info)

        return self.app(environ, custom_start_response)


# ---- ミドルウェアの適用（内側から外側へラップ） ----

application = RequestLoggingMiddleware(SecurityHeadersMiddleware(app))
