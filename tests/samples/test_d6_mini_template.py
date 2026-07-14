"""D6: ミニテンプレート（変数展開 + autoescape）の振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d6_mini_template.py")


def test_autoescape_on_by_default():
    mod = _mod()
    t = mod.MiniTemplate("Hi {{ name }}")
    # 既定で危険な値を無害化する。
    assert t.render({"name": "<b>"}) == "Hi &lt;b&gt;"


def test_mark_safe_passes_through():
    mod = _mod()
    t = mod.MiniTemplate("Hi {{ name }}")
    # mark_safe（__html__ 持ち）だけが素通しを許す。
    assert t.render({"name": mod.mark_safe("<b>")}) == "Hi <b>"


def test_autoescape_off_emits_raw():
    mod = _mod()
    t = mod.MiniTemplate("Hi {{ name }}")
    assert t.render({"name": "<b>"}, autoescape=False) == "Hi <b>"


def test_parse_once_render_many():
    mod = _mod()
    # 1回コンパイルした nodelist を、異なる context で何度も描画できる。
    t = mod.MiniTemplate("{{ greeting }}, {{ name }}!")
    assert t.render({"greeting": "Hi", "name": "Ada"}) == "Hi, Ada!"
    assert t.render({"greeting": "Yo", "name": "Bob"}) == "Yo, Bob!"
