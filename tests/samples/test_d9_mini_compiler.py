"""D9 ミニコンパイラのテスト。

MiniLeaf / MiniWhere / compile_select が
① プレースホルダと params を正しく分離すること（SQLi 防御の核）
② AND / OR / NOT の木を正しく組み立てること
を検証する。
"""
from __future__ import annotations

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d9_mini_compiler.py")


# ────────── MiniLeaf ──────────

class TestMiniLeaf:
    def test_leaf_returns_placeholder_not_value(self):
        """値は SQL 文字列に含まれず、params に入る（SQLi 防御の中心）。"""
        mod = _mod()
        leaf = mod.MiniLeaf("name", "=", "'; DROP TABLE users; --")
        sql, params = leaf.as_sql()

        assert "%s" in sql
        assert "DROP TABLE" not in sql
        assert params == ["'; DROP TABLE users; --"]

    def test_leaf_sql_format(self):
        mod = _mod()
        leaf = mod.MiniLeaf("age", ">", 30)
        sql, params = leaf.as_sql()
        assert sql == "age > %s"
        assert params == [30]

    def test_leaf_with_none_value(self):
        mod = _mod()
        leaf = mod.MiniLeaf("deleted_at", "IS", None)
        sql, params = leaf.as_sql()
        assert sql == "deleted_at IS %s"
        assert params == [None]


# ────────── MiniWhere ──────────

class TestMiniWhere:
    def test_single_child(self):
        mod = _mod()
        where = mod.MiniWhere([mod.MiniLeaf("id", "=", 1)])
        sql, params = where.as_sql()
        assert sql == "id = %s"
        assert params == [1]

    def test_and_connector(self):
        mod = _mod()
        where = mod.MiniWhere(
            [mod.MiniLeaf("age", ">", 20), mod.MiniLeaf("active", "=", True)],
            connector="AND",
        )
        sql, params = where.as_sql()
        assert sql == "age > %s AND active = %s"
        assert params == [20, True]

    def test_or_connector(self):
        mod = _mod()
        where = mod.MiniWhere(
            [mod.MiniLeaf("status", "=", "draft"), mod.MiniLeaf("status", "=", "pending")],
            connector="OR",
        )
        sql, params = where.as_sql()
        assert sql == "status = %s OR status = %s"
        assert params == ["draft", "pending"]

    def test_negated(self):
        mod = _mod()
        where = mod.MiniWhere([mod.MiniLeaf("deleted", "=", True)], negated=True)
        sql, params = where.as_sql()
        assert sql == "NOT (deleted = %s)"
        assert params == [True]

    def test_nested_and_inside_or(self):
        """(a AND b) OR (c) の入れ子。"""
        mod = _mod()
        inner_and = mod.MiniWhere(
            [mod.MiniLeaf("x", "=", 1), mod.MiniLeaf("y", "=", 2)],
            connector="AND",
        )
        outer_or = mod.MiniWhere(
            [inner_and, mod.MiniLeaf("z", "=", 3)],
            connector="OR",
        )
        sql, params = outer_or.as_sql()
        assert sql == "x = %s AND y = %s OR z = %s"
        assert params == [1, 2, 3]

    def test_empty_children_returns_empty(self):
        mod = _mod()
        where = mod.MiniWhere([])
        sql, params = where.as_sql()
        assert sql == ""
        assert params == []

    def test_params_order_matches_placeholders(self):
        """プレースホルダの順序と params の順序が一致すること。"""
        mod = _mod()
        where = mod.MiniWhere(
            [mod.MiniLeaf("a", "=", "A"), mod.MiniLeaf("b", "=", "B"), mod.MiniLeaf("c", "=", "C")],
        )
        sql, params = where.as_sql()
        placeholders = sql.count("%s")
        assert placeholders == 3
        assert params == ["A", "B", "C"]


# ────────── compile_select ──────────

class TestCompileSelect:
    def test_no_where(self):
        mod = _mod()
        sql, params = mod.compile_select("users")
        assert sql == "SELECT * FROM users"
        assert params == []

    def test_with_where(self):
        mod = _mod()
        where = mod.MiniWhere([mod.MiniLeaf("id", "=", 42)])
        sql, params = mod.compile_select("users", where)
        assert sql == "SELECT * FROM users WHERE id = %s"
        assert params == [42]

    def test_sql_injection_value_never_in_sql(self):
        """悪意ある入力が SQL 文字列に混入しないことを確認。"""
        mod = _mod()
        evil = "1; DROP TABLE orders; --"
        where = mod.MiniWhere([mod.MiniLeaf("id", "=", evil)])
        sql, params = mod.compile_select("orders", where)

        assert "DROP TABLE" not in sql
        assert params == [evil]

    def test_multi_condition_where(self):
        mod = _mod()
        where = mod.MiniWhere(
            [mod.MiniLeaf("active", "=", True), mod.MiniLeaf("role", "=", "admin")],
        )
        sql, params = mod.compile_select("users", where)
        assert sql == "SELECT * FROM users WHERE active = %s AND role = %s"
        assert params == [True, "admin"]

    def test_empty_where_omits_where_clause(self):
        mod = _mod()
        where = mod.MiniWhere([])
        sql, params = mod.compile_select("users", where)
        assert "WHERE" not in sql
        assert params == []
