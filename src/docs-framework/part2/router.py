import re
from helpers import read_body, send_json, send_error


class Route:
    """1つのルート定義を保持する"""
    def __init__(self, method, path_pattern, handler):
        self.method = method.upper()
        self.handler = handler
        # パスパターンを正規表現に変換
        # "/users/{user_id}" → "^/users/(?P<user_id>[^/]+)$"
        regex = re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", path_pattern)
        self.pattern = re.compile(f"^{regex}$")

    def match(self, method, path):
        """メソッドとパスがこのルートにマッチするか判定"""
        if self.method != method:
            return None
        m = self.pattern.match(path)
        if m:
            return m.groupdict()
        return None


class Router:
    """ルートの登録とディスパッチを行う"""
    def __init__(self):
        self.routes = []

    def route(self, method, path_pattern):
        """デコレータとしてルートを登録"""
        def decorator(handler):
            self.routes.append(Route(method, path_pattern, handler))
            return handler
        return decorator

    def get(self, path_pattern):
        return self.route("GET", path_pattern)

    def post(self, path_pattern):
        return self.route("POST", path_pattern)

    def put(self, path_pattern):
        return self.route("PUT", path_pattern)

    def delete(self, path_pattern):
        return self.route("DELETE", path_pattern)

    async def dispatch(self, scope, receive, send):
        """scope からメソッドとパスを取り出し、マッチするルートを探す"""
        if scope["type"] != "http":
            return

        method = scope["method"]
        path = scope["path"]

        for route in self.routes:
            params = route.match(method, path)
            if params is not None:
                await route.handler(scope, receive, send, **params)
                return

        # どのルートにもマッチしなかった
        await receive()
        await send_error(send, 404, f"Not Found: {path}")

    async def __call__(self, scope, receive, send):
        """ASGI application として呼び出し可能"""
        await self.dispatch(scope, receive, send)
