"""D8: 遅延評価とチェーンのミニ QuerySet の振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d8_lazy_queryset.py")


def _rows():
    return [
        {"name": "Ada", "active": True},
        {"name": "Bob", "active": False},
        {"name": "Cid", "active": True},
    ]


def test_filter_returns_new_queryset_and_leaves_base_untouched():
    mod = _mod()
    base = mod.LazyQuerySet(_rows())
    actives = base.filter(active=True)
    # ② チェーンは新インスタンス。元 qs の条件は変わらない。
    assert actives is not base
    assert base._filters == []
    assert actives._filters == [{"active": True}]


def test_lazy_no_execution_until_iterated():
    mod = _mod()
    qs = mod.LazyQuerySet(_rows()).filter(active=True)
    # ① 条件を積んだだけでは「実行」していない。
    assert qs._result_cache is None
    assert qs.executions == 0


def test_evaluation_runs_once_and_caches():
    mod = _mod()
    qs = mod.LazyQuerySet(_rows()).filter(active=True)
    first = list(qs)
    second = list(qs)
    # ③ 2 回ループしても「実行」は 1 回（_result_cache が効く）。
    assert qs.executions == 1
    assert [r["name"] for r in first] == ["Ada", "Cid"]
    assert first == second


def test_len_and_bool_go_through_fetch_all():
    mod = _mod()
    qs = mod.LazyQuerySet(_rows()).filter(active=True)
    assert len(qs) == 2
    assert bool(qs) is True
    # len()/bool() も _fetch_all 経由なので、合わせて実行は 1 回。
    assert qs.executions == 1


def test_chained_queryset_evaluates_independently():
    mod = _mod()
    base = mod.LazyQuerySet(_rows())
    actives = base.filter(active=True)
    named = actives.filter(name="Ada")
    list(actives)
    list(named)
    # チェーンした別インスタンスは、それぞれ独立に評価される。
    assert actives.executions == 1
    assert named.executions == 1
    assert [r["name"] for r in named] == ["Ada"]
