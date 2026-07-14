"""D9: WhereNode 風の木を as_sql() してパラメータ化を実証するミニコンパイラ。

本物の ``django.db.models.sql.compiler.SQLCompiler.as_sql`` /
``django.db.models.sql.where.WhereNode.as_sql`` /
``django.db.models.lookups.BuiltinLookup.as_sql`` /
``django.db.models.lookups.Lookup.get_db_prep_lookup`` と並べて読むための教材。
背骨 2 点に絞る。

  ① 値は一度も SQL 文字列に混ざらない（プレースホルダ %s と params リストを分離）
  ② WhereNode 木を AND/OR で connector join して (sql, params) を返す

JOIN・方言・実 DB 接続・transaction は作らない（背骨＝木→SQL+params に絞る）。
"""
from __future__ import annotations


class MiniLeaf:
    """単一の比較条件（本物 BuiltinLookup.as_sql + get_db_prep_lookup の核）。

    as_sql() は (f"{col} {op} %s", [value]) を返す。
    値は SQL 文字列に混ざらず、必ず params リスト側に置かれる。
    """

    def __init__(self, col: str, op: str, value: object) -> None:
        self.col = col
        self.op = op
        self.value = value

    def as_sql(self) -> tuple[str, list]:
        # 本物 get_db_prep_lookup → ("%s", [value])
        # 本物 BuiltinLookup.as_sql → "%s %s" % (lhs_sql, rhs_sql), params
        return (f"{self.col} {self.op} %s", [self.value])


class MiniWhere:
    """条件の木（本物 WhereNode.as_sql の核）。

    children の各 as_sql() を呼んで (sql, params) を集め、
    connector（AND / OR）で sql を join し params を extend する。
    negated=True なら全体を NOT (...) で包む。
    """

    def __init__(
        self,
        children: list,
        connector: str = "AND",
        negated: bool = False,
    ) -> None:
        self.children = children
        self.connector = connector
        self.negated = negated

    def as_sql(self) -> tuple[str, list]:
        result_sql: list[str] = []
        result_params: list = []
        for child in self.children:
            sql, params = child.as_sql()
            if sql:
                result_sql.append(sql)
                result_params.extend(params)

        conn = f" {self.connector} "
        sql_string = conn.join(result_sql)
        if not sql_string:
            return ("", [])
        if self.negated:
            sql_string = f"NOT ({sql_string})"
        return (sql_string, result_params)


def compile_select(table: str, where: MiniWhere | None = None) -> tuple[str, list]:
    """SELECT 全体を組み立てる（本物 SQLCompiler.as_sql の最小骨格）。

    各句の sql と params を別々に集約し、最後に (sql, params) を返す。
    値は params 側にしか存在しない。
    """
    result = [f"SELECT * FROM {table}"]
    params: list = []

    if where is not None:
        where_sql, where_params = where.as_sql()
        if where_sql:
            result.append(f"WHERE {where_sql}")
            params.extend(where_params)

    return (" ".join(result), params)
