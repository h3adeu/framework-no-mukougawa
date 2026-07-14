"""s4_mini_dependant.py — シグネチャ解析と依存木の動作検証。"""
from typing import Annotated

import pytest

from conftest import PART2, load_module

m = load_module(PART2 / "s4_mini_dependant.py")
Depends = m.Depends
MiniDependant = m.MiniDependant
analyze = m.analyze
build_dependant = m.build_dependant


# ---------------------------------------------------------------------------
# analyze — 引数分類
# ---------------------------------------------------------------------------


class TestAnalyze:
    def test_path_param_classified(self):
        kind, _ = analyze("item_id", int, None, frozenset({"item_id"}))
        assert kind == "path"

    def test_query_param_classified(self):
        kind, _ = analyze("q", str, "", frozenset())
        assert kind == "query"

    def test_depends_default_value(self):
        def get_db():
            pass

        kind, func = analyze("db", None, Depends(get_db), frozenset())
        assert kind == "depends"
        assert func is get_db

    def test_annotated_depends(self):
        def get_db():
            pass

        kind, func = analyze("db", Annotated[None, Depends(get_db)], None, frozenset())
        assert kind == "depends"
        assert func is get_db

    def test_no_annotation_no_default_is_query(self):
        import inspect

        kind, _ = analyze("x", inspect.Parameter.empty, inspect.Parameter.empty, frozenset())
        assert kind == "query"


# ---------------------------------------------------------------------------
# build_dependant — 依存木の構築
# ---------------------------------------------------------------------------


class TestBuildDependant:
    def test_flat_endpoint(self):
        def ep(item_id: int, q: str = ""):
            pass

        d = build_dependant(ep, frozenset({"item_id"}))
        assert d.call is ep
        assert d.path_params == ["item_id"]
        assert d.query_params == ["q"]
        assert d.dependencies == []

    def test_depends_creates_subdependant(self):
        def get_db():
            pass

        def ep(item_id: int, db=Depends(get_db)):
            pass

        d = build_dependant(ep, frozenset({"item_id"}))
        assert d.path_params == ["item_id"]
        assert d.query_params == []
        assert len(d.dependencies) == 1
        assert d.dependencies[0].call is get_db

    def test_nested_depends_creates_tree(self):
        def get_config():
            pass

        def get_db(cfg=Depends(get_config)):
            pass

        def ep(item_id: int, db=Depends(get_db)):
            pass

        d = build_dependant(ep, frozenset({"item_id"}))
        assert len(d.dependencies) == 1
        sub = d.dependencies[0]
        assert sub.call is get_db
        assert len(sub.dependencies) == 1
        assert sub.dependencies[0].call is get_config

    def test_annotated_depends_in_endpoint(self):
        def get_current_user():
            pass

        def ep(user: Annotated[None, Depends(get_current_user)], q: str = ""):
            pass

        d = build_dependant(ep, frozenset())
        assert len(d.dependencies) == 1
        assert d.dependencies[0].call is get_current_user
        assert d.query_params == ["q"]

    def test_result_is_mini_dependant_instance(self):
        def ep():
            pass

        d = build_dependant(ep, frozenset())
        assert isinstance(d, MiniDependant)
