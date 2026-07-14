import sys
import traceback


class ErrorHandlingMiddleware:
    def __init__(self, app, debug=False):
        self.app = app
        self.debug = debug

    def __call__(self, environ, start_response):
        try:
            return self.app(environ, start_response)
        except Exception:
            # スタックトレースを標準エラー出力に記録
            traceback.print_exc(file=sys.stderr)

            if self.debug:
                # デバッグモード：スタックトレースをレスポンスに含める
                tb = traceback.format_exc()
                body = f"Internal Server Error\n\n{tb}".encode("utf-8")
            else:
                # 本番モード：詳細は隠す
                body = b"Internal Server Error"

            start_response("500 Internal Server Error", [
                ("Content-Type", "text/plain; charset=utf-8"),
                ("Content-Length", str(len(body))),
            ])
            return [body]
