import sys


class EnvironDebugMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        print("=== environ dump ===", file=sys.stderr)
        for key in sorted(environ):
            value = environ[key]
            if isinstance(value, str):
                print(f"  {key}: {value!r}", file=sys.stderr)
        print("=== end ===", file=sys.stderr)
        return self.app(environ, start_response)
