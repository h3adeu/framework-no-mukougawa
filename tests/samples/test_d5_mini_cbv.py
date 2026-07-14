"""D5: 玩具 CBV（as_view/dispatch・mixin/MRO）の振る舞い検証。"""
from __future__ import annotations

import pytest

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d5_mini_cbv.py")


def test_dispatch_routes_get_to_get_method():
    mod = _mod()

    class GreetView(mod.View):
        def get(self, request, *args, **kwargs):
            return f"hello {kwargs.get('name')}"

    view = GreetView.as_view()
    assert view(mod.FakeRequest("GET"), name="ada") == "hello ada"


def test_dispatch_405_for_undefined_method():
    mod = _mod()

    class GreetView(mod.View):
        def get(self, request, *args, **kwargs):
            return "ok"

    view = GreetView.as_view()
    status, allow = view(mod.FakeRequest("POST"))
    assert status == 405
    assert "GET" in allow  # Allow ヘッダに定義済みメソッドが並ぶ


def test_as_view_rejects_http_method_name_as_initkwarg():
    mod = _mod()
    # initkwargs が振り分けメソッド名と衝突したら起動経路で TypeError。
    with pytest.raises(TypeError):
        mod.View.as_view(get="oops")


def test_template_view_merges_context_via_mro():
    mod = _mod()

    class PageView(mod.MiniTemplateView):
        template_name = "page.html"

    view = PageView.as_view()
    out = view(mod.FakeRequest("GET"))
    # get(ContextMixin) → render_to_response(TemplateResponseMixin) を MRO で合成。
    assert "page.html" in out
    assert "view" in out  # ContextMixin が view を文脈へ注入
