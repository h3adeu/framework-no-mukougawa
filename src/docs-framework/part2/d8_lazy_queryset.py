"""D8: 遅延評価とチェーンだけを再現するミニ QuerySet。

本物の ``django.db.models.QuerySet`` と並べて読むための教材。背骨 3 点に絞る。

  ① 「クエリの定義」（_filters）と「結果」（_result_cache）を分けて持つ
  ② filter はチェーンで新インスタンスを返し、元は不変（_clone）
  ③ 評価は初回アクセスで一度だけ走り、以後はキャッシュ（_fetch_all）

クエリ木の構築（Q→WhereNode）や SQL 文字列化は作らない（それは本物／D9）。
ここでの「実行」は、メモリ上のリストを条件で絞る処理に置き換えている。
"""
from __future__ import annotations


class LazyQuerySet:
    def __init__(self, source, filters=None):
        self._source = source                  # メモリ上の「テーブル」（dict のリスト）
        self._filters = list(filters or [])    # クエリ木の代わり＝積まれた条件
        self._result_cache = None              # None＝未評価の印（本物と同じ）
        self.executions = 0                    # 「DB を叩いた」回数（観測用）

    def _clone(self, extra=None):
        # チェーンは新インスタンス。_result_cache も executions も引き継がない。
        filters = self._filters + ([extra] if extra else [])
        return LazyQuerySet(self._source, filters)

    def filter(self, **kwargs):
        # 条件を積むだけ。ここでは絞り込み（＝SQL 相当）はまだ走らない。
        return self._clone(extra=kwargs)

    def _fetch_all(self):
        # _result_cache が None のときだけ評価する。初回1回・以後キャッシュ。
        if self._result_cache is None:
            self.executions += 1
            rows = self._source
            for cond in self._filters:
                rows = [r for r in rows if all(r.get(k) == v for k, v in cond.items())]
            self._result_cache = list(rows)

    def __iter__(self):
        self._fetch_all()
        return iter(self._result_cache)

    def __len__(self):
        self._fetch_all()
        return len(self._result_cache)

    def __bool__(self):
        self._fetch_all()
        return bool(self._result_cache)
