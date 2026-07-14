"""D4: reduce で入れ子クロージャを畳む玩具ミドルウェアチェーン。

本物の ``django.core.handlers.base.load_middleware`` が
``for middleware_path in reversed(settings.MIDDLEWARE): handler = ...(mw_instance)``
で行う「末尾から畳んでタマネギを作る」核と、``_get_response`` の
「process_view が応答を返したらビューを呼ばず短絡する」核だけを再現する教材。

- ``build_chain``: ``reduce(lambda inner, factory: factory(inner), reversed(mws), view)``
  の一行で「MIDDLEWARE を末尾から畳む」を再現する。結果、リスト先頭の
  ミドルウェアが最も外側（最初にリクエストを見る層）になる。
- 各ミドルウェアは「一つ内側のハンドラ（get_response）」を受け取り、
  ``request -> response`` の callable を返すファクトリ。通過時に
  外in -> 内in -> view -> 内out -> 外out のログを積む。
- 短絡: get_response を呼ばずに応答を返す枝を持つミドルウェアを挟むと、
  内側（とビュー）は一度も呼ばれない（CSRF 403 の「ビューを呼ばず break」相当）。
"""
from __future__ import annotations

from functools import reduce


def build_chain(middleware_factories, view):
    """ミドルウェアのファクトリ列とビューから 1 本の callable チェーンを組む。

    本物 ``load_middleware`` と同じく末尾から畳むので、リスト先頭の
    ミドルウェアが最も外側（最初にリクエストを見る層）になる。
    """
    return reduce(
        lambda inner, factory: factory(inner),
        reversed(middleware_factories),
        view,
    )


def logging_middleware(name, log):
    """通過を記録するだけの素通しミドルウェア（外in -> 内in -> view -> 内out -> 外out）。"""

    def factory(get_response):
        def middleware(request):
            log.append(f"{name}:in")
            response = get_response(request)  # 一つ内側へ降りる
            log.append(f"{name}:out")
            return response

        return middleware

    return factory


def short_circuit_middleware(name, log, response):
    """get_response を呼ばずに応答を返す＝内側を短絡するミドルウェア。

    CSRF 検証に失敗して 403 を返し、ビューを呼ばずに break する
    ``_get_response`` の短絡に相当する。
    """

    def factory(get_response):
        def middleware(request):
            log.append(f"{name}:short-circuit")
            return response  # 内側（ビュー）を呼ばない

        return middleware

    return factory
