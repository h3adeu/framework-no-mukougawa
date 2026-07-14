"""D2: 玩具 QueryDict ＋ ミニ multipart パーサ。

本物の ``django.http.QueryDict`` / ``django.http.multipartparser.MultiPartParser``
と並べて読むための教材。クエリ文字列や multipart 本文という「同じキーが
複数回現れうる」生データを、Django がどう辞書に畳むかの核だけを再現する。

- 最後の値を返す ``__getitem__`` と全値を返す ``getlist`` の使い分け
- 生成後イミュータブル（``request.GET`` が誤って書き換えられない）
- boundary でパートに割り、各パートを値かファイルに振り分ける multipart
"""
from __future__ import annotations

from urllib.parse import unquote_plus


class MiniQueryDict:
    """同じキーに複数の値を保持する読み取り専用の辞書。

    本物の QueryDict と同じく、添字アクセスは「最後の値」、``getlist`` で
    「全値」を返す。``mutable=True`` で生成したときだけ書き換えられる。
    """

    def __init__(self, query_string="", mutable=False):
        self._store: dict[str, list[str]] = {}
        self._mutable = True  # 構築中だけ書き込みを許す
        for pair in query_string.split("&"):
            if not pair:
                continue
            key, _, raw = pair.partition("=")
            self._store.setdefault(unquote_plus(key), []).append(unquote_plus(raw))
        self._mutable = mutable  # 構築後は指定に従う（既定は不変）

    def __getitem__(self, key):
        return self._store[key][-1]  # 最後の値

    def getlist(self, key):
        return list(self._store.get(key, []))  # 全値のコピー

    def __contains__(self, key):
        return key in self._store

    def __setitem__(self, key, value):
        if not self._mutable:
            raise TypeError("This MiniQueryDict instance is immutable")
        self._store.setdefault(key, []).append(value)


def parse_query(query_string):
    """``a=1&a=2&b=3`` を MiniQueryDict（既定で不変）に畳む。"""
    return MiniQueryDict(query_string, mutable=False)


def parse_multipart(body, boundary):
    """multipart/form-data 本文を (fields, files) に振り分ける最小パーサ。

    各パートの Content-Disposition から name と filename を読み、filename が
    あればファイル、無ければ通常フィールドとして扱う（本物の FIELD/FILE 振り分け）。
    戻り値: (fields: MiniQueryDict, files: dict[name -> (filename, bytes)])。
    """
    delimiter = b"--" + boundary.encode()
    fields = MiniQueryDict(mutable=True)
    files: dict[str, tuple[str, bytes]] = {}
    for part in body.split(delimiter):
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue  # 先頭・末尾の境界の余白
        header_blob, _, content = part.partition(b"\r\n\r\n")
        headers = header_blob.decode("latin-1")
        name = _disposition_value(headers, "name")
        filename = _disposition_value(headers, "filename")
        if name is None:
            continue
        if filename is not None:
            files[name] = (filename, content)  # ファイルは生バイトで保持
        else:
            fields[name] = content.decode("utf-8")  # フィールドは文字列
    return fields, files


def _disposition_value(headers, key):
    """Content-Disposition ヘッダから ``key="value"`` を取り出す（無ければ None）。"""
    marker = f'{key}="'
    start = headers.find(marker)
    if start == -1:
        return None
    start += len(marker)
    end = headers.find('"', start)
    return headers[start:end]
