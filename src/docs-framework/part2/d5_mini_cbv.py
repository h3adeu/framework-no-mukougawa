"""D5: as_view/dispatch と mixin/MRO を再現する玩具 CBV。

本物の ``django.views.generic.base`` の ``View.as_view``/``setup``/``dispatch``・
``TemplateView(TemplateResponseMixin, ContextMixin, View)`` と並べて読むための教材。

- ``View.as_view(cls, **initkwargs)`` が ``view(request)`` クロージャを返す
  （``self = cls(**initkwargs)`` → ``self.setup`` → ``self.dispatch``）。
- ``dispatch`` が ``getattr(self, request.method.lower(), http_method_not_allowed)``
  で「メソッド名 = HTTP メソッド名」に振り分け、未定義メソッドは 405。
- ``ContextMixin.get_context_data`` ＋ ``TemplateResponseMixin.render_to_response``
  の最小版を持つ ``MiniTemplateView(TemplateResponseMixin, ContextMixin, View)`` で
  ``super()`` 連鎖と MRO（メソッド解決順）を体感する（テンプレートは f-string スタブ）。
"""
from __future__ import annotations


class FakeRequest:
    """method 文字列だけ持つリクエストのスタブ。"""

    def __init__(self, method):
        self.method = method


class View:
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def __init__(self, **initkwargs):
        for key, value in initkwargs.items():
            setattr(self, key, value)

    @classmethod
    def as_view(cls, **initkwargs):
        # initkwargs が振り分けメソッド名を侵さないことを起動経路で保証する。
        for key in initkwargs:
            if key in cls.http_method_names:
                raise TypeError(f"メソッド名 {key} は as_view の引数にできません")

        def view(request, *args, **kwargs):
            self = cls(**initkwargs)
            self.setup(request, *args, **kwargs)
            return self.dispatch(request, *args, **kwargs)

        view.view_class = cls  # ResolverMatch がクラス名を取り出す手がかり
        return view

    def setup(self, request, *args, **kwargs):
        self.request = request
        self.args = args
        self.kwargs = kwargs

    def dispatch(self, request, *args, **kwargs):
        # メソッド名 = HTTP メソッド名。未定義なら http_method_not_allowed。
        handler = getattr(self, request.method.lower(), self.http_method_not_allowed)
        return handler(request, *args, **kwargs)

    def http_method_not_allowed(self, request, *args, **kwargs):
        allowed = [m.upper() for m in self.http_method_names if hasattr(self, m)]
        return (405, f"Allow: {', '.join(allowed)}")


class ContextMixin:
    def get_context_data(self, **kwargs):
        kwargs.setdefault("view", self)  # 自分自身を文脈に入れる
        return kwargs


class TemplateResponseMixin:
    template_name = None

    def render_to_response(self, context):
        # 本物は遅延オブジェクト TemplateResponse を返す。玩具は f-string で即時描画。
        return f"<{self.template_name}>{context}"


class MiniTemplateView(TemplateResponseMixin, ContextMixin, View):
    """get が「文脈収集（ContextMixin）→ 描画（TemplateResponseMixin）」を協調させる。"""

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        return self.render_to_response(context)
