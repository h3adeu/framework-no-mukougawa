import sys
import time


class LoggingMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        method = environ["REQUEST_METHOD"]
        path = environ.get("PATH_INFO", "/")
        start_time = time.time()

        # ステータスコードをキャプチャするためにstart_responseをラップ
        captured_status = [None]

        def custom_start_response(status, headers, exc_info=None):
            captured_status[0] = status
            return start_response(status, headers, exc_info)

        # 元のアプリケーションを呼び出す
        result = self.app(environ, custom_start_response)

        elapsed = (time.time() - start_time) * 1000
        status = captured_status[0] or "unknown"
        print(
            f'{method} {path} → {status} ({elapsed:.1f}ms)',
            file=sys.stderr,
        )

        return result
