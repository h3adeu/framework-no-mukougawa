"""D3: converter 付き玩具ルータの振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _router():
    mod = load_module(PART2 / "d3_mini_router.py")
    r = mod.MiniRouter()
    r.register("users/<int:user_id>/", "user_detail", name="user-detail")
    r.register("tags/<slug>/", "tag_view", name="tag")  # 型省略は str 扱い
    return mod, r


def test_resolve_converts_int():
    _mod, r = _router()
    view, kwargs = r.resolve("users/42/")
    assert view == "user_detail"
    assert kwargs == {"user_id": 42}  # "42" → 42 に型変換
    assert isinstance(kwargs["user_id"], int)


def test_resolve_str_default():
    _mod, r = _router()
    view, kwargs = r.resolve("tags/python/")
    assert view == "tag_view"
    assert kwargs == {"slug": "python"}


def test_resolve_returns_none_on_type_mismatch():
    _mod, r = _router()
    # int パスに非数字 → converter.to_python が失敗 → マッチせず None
    assert r.resolve("users/abc/") is None


def test_resolve_returns_none_on_no_match():
    _mod, r = _router()
    assert r.resolve("nope/") is None


def test_reverse_builds_url_with_to_url():
    _mod, r = _router()
    assert r.reverse("user-detail", user_id=42) == "users/42/"
    assert r.reverse("tag", slug="django") == "tags/django/"
