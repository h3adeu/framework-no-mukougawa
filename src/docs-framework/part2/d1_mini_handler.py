"""D1: WSGIHandler の骨格を最小再現する MiniHandler。

本物の ``django.core.handlers.wsgi.WSGIHandler`` と並べて読むための教材。
「起動時に一度だけ済ませること」と「リクエストごとに回すこと」の線引きを
体感するのが狙い。GET/POST/body の解剖（本物の WSGIRequest がやること）は
D2 へ送り、ここでは「environ をそのまま META にする受け渡し」だけ模す。

ビュー・ミドルウェアの約束ごと（本書内の最小規約）:

- ビュー   : ``view(request) -> dict``。``{"status": int, "body": bytes|str,
             "headers": list, ...}`` を返す。
- ミドルウェア: ``mw(get_response) -> (request -> dict)``。内側を受け取り
             外側を返すファクトリ（本物の「玉ねぎ」の最小形）。
"""
from __future__ import annotations


class MiniRequest:
    """environ 辞書から method / path / META だけを写し取る最小リクエスト。

    本物の WSGIRequest は ``self.META = environ`` と辞書をそのまま参照する。
    その一点だけを再現する（GET/POST/body の遅延構築は D2）。
    """

    def __init__(self, environ):
        self.environ = environ
        self.META = environ  # 本物も environ を別名参照するだけ
        self.method = environ["REQUEST_METHOD"].upper()
        self.path = environ.get("PATH_INFO", "/") or "/"


class MiniHandler:
    """WSGIHandler の骨格を最小再現した WSGI callable。

    - ``__init__``: 起動時に一度だけ ``setup()`` とチェーン構築を行う。
    - ``__call__`` : リクエストごとに request を作りチェーンへ通す。
    """

    request_class = MiniRequest

    def __init__(self, view, middleware=()):
        self.setup()  # 起動時一度きり（本物の django.setup 相当）
        # 「リクエスト開始」フック。本物は signals.request_started に
        # close_old_connections などが接続されている。
        self.request_started_log = []
        # ミドルウェアを一度だけ畳んで一本の callable にする（本物の load_middleware）。
        self.chain = self.build_chain(view, middleware)

    def setup(self):
        """設定読込・アプリ初期化のスタブ（本物は apps.populate）。"""
        self.ready = True

    def build_chain(self, view, middleware):
        """ミドルウェアを内側から畳む。reversed で「先頭ほど外側」になる。"""
        handler = view
        for mw in reversed(middleware):
            handler = mw(handler)
        return handler

    def __call__(self, environ, start_response):
        # ① リクエスト単位の前処理（本物は set_script_prefix）
        environ.setdefault("SCRIPT_NAME", "")
        # ② environ → request（本物の self.request_class(environ)）
        request = self.request_class(environ)
        # ③ リクエスト開始を通知（本物の signals.request_started.send）
        self.request_started_log.append(request.path)
        # ④ チェーンを実行（本物の get_response：ミドルウェア→ビュー）
        response = self.chain(request)
        # ⑤ status / headers を組み立てる
        status = "%d %s" % (response["status"], response.get("reason", "OK"))
        headers = list(response.get("headers", []))
        # ⑥ WSGI の約束ごとでサーバへ渡す
        start_response(status, headers)
        # ⑦ サーバが wsgi.file_wrapper を提供し、ファイル応答ならそれに委譲
        file_to_stream = response.get("file_to_stream")
        wrapper = environ.get("wsgi.file_wrapper")
        if file_to_stream is not None and wrapper is not None:
            return wrapper(file_to_stream, response.get("block_size", 8192))
        # ⑧ バイト列のイテラブルを返す
        body = response["body"]
        return [body if isinstance(body, bytes) else body.encode("utf-8")]
