"""s5_mini_solver.py — ミニ DI ソルバの動作検証。"""
from conftest import PART2, load_module

m = load_module(PART2 / "s5_mini_solver.py")
MiniDependant = m.MiniDependant
SolvedResult = m.SolvedResult
solve = m.solve


# ---------------------------------------------------------------------------
# leaf 引数（params）の収集
# ---------------------------------------------------------------------------


class TestLeafParams:
    def test_leaf_params_resolved_from_request_data(self):
        dep = MiniDependant(lambda: None, params=["item_id"])
        result = solve(dep, {"item_id": 42})
        assert result.values["item_id"] == 42
        assert result.errors == []

    def test_missing_required_param_produces_error(self):
        dep = MiniDependant(lambda: None, params=["item_id"])
        result = solve(dep, {})
        assert result.errors
        assert "item_id" in result.errors[0]


# ---------------------------------------------------------------------------
# 依存解決（dependencies）
# ---------------------------------------------------------------------------


class TestDependencies:
    def test_single_dependency_resolved(self):
        def get_db():
            return "db_session"

        db_dep = MiniDependant(get_db, name="db", params=[])
        ep_dep = MiniDependant(lambda: None, params=[], dependencies=[db_dep])
        result = solve(ep_dep, {})
        assert result.values["db"] == "db_session"
        assert result.errors == []

    def test_nested_dependency_resolved_bottom_up(self):
        order = []

        def get_config():
            order.append("config")
            return "cfg"

        def get_db(get_config):
            order.append("db")
            return f"db({get_config})"

        cfg_dep = MiniDependant(get_config, name="get_config")
        db_dep = MiniDependant(get_db, name="db", dependencies=[cfg_dep])
        ep_dep = MiniDependant(lambda: None, dependencies=[db_dep])
        result = solve(ep_dep, {})
        assert order == ["config", "db"]
        assert result.values["db"] == "db(cfg)"

    def test_sub_dep_errors_propagate_to_parent(self):
        def get_db(conn_str):
            return f"db@{conn_str}"

        db_dep = MiniDependant(get_db, name="db", params=["conn_str"])
        ep_dep = MiniDependant(lambda: None, dependencies=[db_dep])
        result = solve(ep_dep, {})
        assert result.errors
        assert "conn_str" in result.errors[0]


# ---------------------------------------------------------------------------
# 依存キャッシュ
# ---------------------------------------------------------------------------


class TestDependencyCache:
    def test_same_dep_called_once_with_cache(self):
        call_count = [0]

        def get_db():
            call_count[0] += 1
            return "session"

        dep_a = MiniDependant(get_db, name="db_a")
        dep_b = MiniDependant(get_db, name="db_b")
        ep_dep = MiniDependant(lambda: None, dependencies=[dep_a, dep_b])
        result = solve(ep_dep, {}, {})
        assert call_count[0] == 1
        assert result.values["db_a"] == "session"
        assert result.values["db_b"] == "session"

    def test_use_cache_false_calls_twice(self):
        call_count = [0]

        def get_db():
            call_count[0] += 1
            return f"session_{call_count[0]}"

        dep_a = MiniDependant(get_db, name="db_a", use_cache=False)
        dep_b = MiniDependant(get_db, name="db_b", use_cache=False)
        ep_dep = MiniDependant(lambda: None, dependencies=[dep_a, dep_b])
        solve(ep_dep, {}, {})
        assert call_count[0] == 2

    def test_cache_shared_across_deps_and_params(self):
        def get_token():
            return "tok"

        tok_dep = MiniDependant(get_token, name="tok")
        ep_dep = MiniDependant(
            lambda: None, params=["q"], dependencies=[tok_dep]
        )
        result = solve(ep_dep, {"q": "hello"}, {})
        assert result.values["tok"] == "tok"
        assert result.values["q"] == "hello"
