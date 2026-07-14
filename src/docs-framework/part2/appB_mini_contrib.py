"""
付録B — contrib ミドルウェアの骨格: 遅延ユーザ・セッション・順序依存。

本物との対応:
  MiniLazyUser      ←  django.utils.functional.SimpleLazyObject
  MiniSessionMiddleware ←  django.contrib.sessions.middleware.SessionMiddleware
  MiniAuthMiddleware    ←  django.contrib.auth.middleware.AuthenticationMiddleware

意図的に省いたもの: 認証ハッシュ・backend・Cookie 署名・DB 接続・async 版。
"""


class MiniLazyUser:
    """初回アクセスまで loader() を呼ばない遅延プロキシ。"""

    def __init__(self, loader):
        object.__setattr__(self, "_loader", loader)
        object.__setattr__(self, "_wrapped", None)

    def _setup(self):
        wrapped = object.__getattribute__(self, "_loader")()
        object.__setattr__(self, "_wrapped", wrapped)

    def _resolve(self):
        wrapped = object.__getattribute__(self, "_wrapped")
        if wrapped is None:
            self._setup()
            wrapped = object.__getattribute__(self, "_wrapped")
        return wrapped

    def __getattr__(self, name):
        return getattr(self._resolve(), name)

    def __getitem__(self, key):
        return self._resolve()[key]


class MiniSessionMiddleware:
    """セッションの遅延ロードと modified 時の条件付き保存。"""

    def __init__(self, get_response, cookie_store: dict):
        self.get_response = get_response
        self.cookie_store = cookie_store  # {session_key: dict} の偽ストア

    def __call__(self, request):
        self.process_request(request)
        response = self.get_response(request)
        return self.process_response(request, response)

    def process_request(self, request):
        key = request.get("COOKIES", {}).get("sessionid")
        # SessionStore(key) と同じ: dict をラップするだけで DB は引かない
        request["session"] = dict(self.cookie_store.get(key, {}))
        request["_session_key"] = key
        request["_session_modified"] = False

    def process_response(self, request, response):
        if request.get("_session_modified"):
            new_key = "key-" + str(len(self.cookie_store) + 1)
            self.cookie_store[new_key] = dict(request["session"])
            response["Set-Cookie"] = f"sessionid={new_key}"
        return response


class MiniAuthMiddleware:
    """request.user を SimpleLazyObject で差し込む。session の存在が前提。"""

    def __init__(self, get_response, user_db: dict):
        self.get_response = get_response
        self.user_db = user_db  # {user_id: user_obj} の偽 DB

    def __call__(self, request):
        self.process_request(request)
        return self.get_response(request)

    def process_request(self, request):
        if "session" not in request:
            raise RuntimeError(
                "MiniSessionMiddleware を MiniAuthMiddleware より先に置いてください。"
            )
        request["user"] = MiniLazyUser(lambda: self._load_user(request))

    def _load_user(self, request):
        user_id = request["session"].get("user_id")
        return self.user_db.get(user_id, {"username": "anonymous", "is_authenticated": False})
