"""
src/docs-framework/part2/b1_mini_asgi_handler.py — scope→META 翻訳とコア共有

本物:
  django/core/handlers/asgi.py  — ASGIRequest.__init__ / ASGIHandler.__call__ / read_body / send_response
  django/core/asgi.py           — get_asgi_application

比較対象: D1 の WSGI ミニハンドラ（同じ get_response を共有）
"""


def scope_to_meta(scope: dict) -> dict:
    """ASGI scope を Django の META（WSGI 形式）に組み替える。

    本物: ASGIRequest.__init__ の META 組み立て部。
    「境界で翻訳・コアを共有」の核 — REQUEST_METHOD/QUERY_STRING/HTTP_* を
    生成することで、URL 解決・ミドルウェア・ビューが WSGI と区別なく動く。
    """
    query_string = scope.get("query_string", b"")
    if isinstance(query_string, bytes):
        query_string = query_string.decode()

    meta = {
        "REQUEST_METHOD": scope["method"].upper(),
        "QUERY_STRING": query_string,
        "PATH_INFO": scope["path"],
    }

    # ヘッダを HTTP_* / CONTENT_TYPE / CONTENT_LENGTH へ変換
    for name, value in scope.get("headers", []):
        name = name.decode("latin1")
        # アンダースコアを含むヘッダは偽装防止のために除外（本物と同じ）
        if "_" in name:
            continue
        if name == "content-type":
            meta["CONTENT_TYPE"] = value.decode("latin1")
        elif name == "content-length":
            meta["CONTENT_LENGTH"] = value.decode("latin1")
        else:
            key = "HTTP_" + name.upper().replace("-", "_")
            meta[key] = value.decode("latin1")

    return meta


async def read_body(receive) -> bytes:
    """http.request イベントを消費して本文を返す。

    本物: ASGIHandler.read_body — SpooledTemporaryFile に貯める。
    ここでは小規模サンプルなのでメモリに直結合。
    """
    body = b""
    while True:
        message = await receive()
        body += message.get("body", b"")
        if not message.get("more_body", False):
            break
    return body


class MiniASGIHandler:
    """ASGI ハンドラの骨格。

    本物: ASGIHandler(base.BaseHandler)
    __call__ が scope/receive/send を受け取り、
    共有の get_response を呼ぶ構造を最小再現する。
    ThreadSensitiveContext・disconnect 並行監視・chunk 送出は省略。
    """

    def __init__(self, get_response):
        self.get_response = get_response

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            raise ValueError("HTTP のみ対応")

        body = await read_body(receive)
        meta = scope_to_meta(scope)

        # D1 の WSGI ハンドラと「同じ get_response」を呼ぶ
        request = {"META": meta, "body": body}
        response = self.get_response(request)

        # http.response.start + http.response.body の 2 イベント送出
        await send(
            {
                "type": "http.response.start",
                "status": response["status"],
                "headers": [
                    (k.encode(), v.encode())
                    for k, v in response.get("headers", {}).items()
                ],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": response.get("body", b""),
                "more_body": False,
            }
        )
