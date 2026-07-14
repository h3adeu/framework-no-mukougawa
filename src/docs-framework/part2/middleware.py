import sys
import time
import traceback
import uuid


class LoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope["method"]
        path = scope["path"]
        start_time = time.time()

        # ステータスコードを傍受するために send をラップ
        status_code = None

        async def logging_send(event):
            nonlocal status_code
            if event["type"] == "http.response.start":
                status_code = event["status"]
            await send(event)

        try:
            await self.app(scope, receive, logging_send)
        finally:
            elapsed = (time.time() - start_time) * 1000
            status = status_code or "???"
            print(
                f"{method} {path} → {status} ({elapsed:.1f}ms)",
                file=sys.stderr,
            )


class ErrorHandlingMiddleware:
    def __init__(self, app, debug=False):
        self.app = app
        self.debug = debug

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def guarded_send(event):
            nonlocal response_started
            if event["type"] == "http.response.start":
                response_started = True
            await send(event)

        try:
            await self.app(scope, receive, guarded_send)
        except Exception:
            traceback.print_exc(file=sys.stderr)

            if response_started:
                return

            if self.debug:
                body = traceback.format_exc().encode("utf-8")
            else:
                body = b"Internal Server Error"

            await send({
                "type": "http.response.start",
                "status": 500,
                "headers": [
                    [b"content-type", b"text/plain; charset=utf-8"],
                    [b"content-length", str(len(body)).encode()],
                ],
            })
            await send({
                "type": "http.response.body",
                "body": body,
            })


class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app
        self.security_headers = [
            [b"x-content-type-options", b"nosniff"],
            [b"x-frame-options", b"DENY"],
            [b"x-xss-protection", b"1; mode=block"],
        ]

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def add_headers_send(event):
            if event["type"] == "http.response.start":
                existing_headers = list(event.get("headers", []))
                existing_headers.extend(self.security_headers)
                event = {
                    "type": event["type"],
                    "status": event["status"],
                    "headers": existing_headers,
                }
            await send(event)

        await self.app(scope, receive, add_headers_send)


class RequestIdMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())

        if "state" not in scope:
            scope["state"] = {}
        scope["state"]["request_id"] = request_id

        async def add_request_id_send(event):
            if event["type"] == "http.response.start":
                headers = list(event.get("headers", []))
                headers.append([b"x-request-id", request_id.encode()])
                event = {
                    "type": event["type"],
                    "status": event["status"],
                    "headers": headers,
                }
            await send(event)

        await self.app(scope, receive, add_request_id_send)
