"""D4: reduce 玩具ミドルウェアチェーンの振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d4_middleware_chain.py")


def test_onion_order():
    mod = _mod()
    log = []

    def view(request):
        log.append("view")
        return "200 OK"

    outer = mod.logging_middleware("outer", log)
    inner = mod.logging_middleware("inner", log)
    chain = mod.build_chain([outer, inner], view)

    response = chain({})
    assert response == "200 OK"
    # 先頭 outer が最外層: 外in -> 内in -> view -> 内out -> 外out のタマネギ順。
    assert log == ["outer:in", "inner:in", "view", "inner:out", "outer:out"]


def test_short_circuit_skips_inner_and_view():
    mod = _mod()
    log = []

    def view(request):
        log.append("view")
        return "200 OK"

    outer = mod.logging_middleware("outer", log)
    blocker = mod.short_circuit_middleware("csrf", log, "403 Forbidden")
    inner = mod.logging_middleware("inner", log)
    chain = mod.build_chain([outer, blocker, inner], view)

    response = chain({})
    assert response == "403 Forbidden"
    # blocker が get_response を呼ばないので inner も view も実行されない。
    assert "view" not in log
    assert "inner:in" not in log
    # outer は通過し、blocker で短絡、戻りで outer:out だけが走る。
    assert log == ["outer:in", "csrf:short-circuit", "outer:out"]
