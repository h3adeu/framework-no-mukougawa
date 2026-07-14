"""
src/docs-framework/part2/s5_mini_solver.py — 依存木を解くミニ DI ソルバ

本物: fastapi/dependencies/utils.py の solve_dependencies / SolvedDependency
"""
from __future__ import annotations

from typing import Any


class MiniDependant:
    """コンパイル済みシグネチャのミニ版（本物: fastapi.dependencies.models.Dependant）。

    S4 の build_dependant が作り、S5 の solve が解く。
    """

    def __init__(
        self,
        call: Any,
        name: str | None = None,
        params: list[str] | None = None,
        dependencies: list[MiniDependant] | None = None,
        use_cache: bool = True,
    ) -> None:
        self.call = call
        self.name = name if name is not None else getattr(call, "__name__", "")
        self.params = params or []
        self.dependencies = dependencies or []
        self.use_cache = use_cache

    @property
    def cache_key(self) -> Any:
        """依存キャッシュの鍵（本物: Dependant.cache_key = (call, scopes, scope)）。"""
        return self.call


class SolvedResult:
    """依存解決の結果（本物: fastapi.dependencies.utils.SolvedDependency）。"""

    def __init__(self) -> None:
        self.values: dict[str, Any] = {}
        self.errors: list[str] = []


def solve(
    dependant: MiniDependant,
    request_data: dict[str, Any],
    cache: dict[Any, Any] | None = None,
) -> SolvedResult:
    """依存木をボトムアップで解く（本物: solve_dependencies の核）。

    各サブ依存を先に再帰 solve → call(**sub_values) → cache に格納。
    leaf は request_data から取り出す。errors を蓄積して返す（→422）。
    """
    if cache is None:
        cache = {}

    result = SolvedResult()

    for sub in dependant.dependencies:
        # 依存キャッシュ：同一リクエスト内で同じ依存は1回だけ呼ぶ
        if sub.use_cache and sub.cache_key in cache:
            result.values[sub.name] = cache[sub.cache_key]
            continue
        # サブ依存のサブ依存を先に解く（ボトムアップ）
        sub_result = solve(sub, request_data, cache)
        if sub_result.errors:
            result.errors.extend(sub_result.errors)
            continue
        # サブ依存本体を呼び出す
        solved = sub.call(**sub_result.values)
        result.values[sub.name] = solved
        if sub.use_cache and sub.cache_key not in cache:
            cache[sub.cache_key] = solved

    # leaf 引数（path/query/header 等）を request_data から収集・検証
    for param in dependant.params:
        if param not in request_data:
            result.errors.append(f"missing required param: {param!r}")
        else:
            result.values[param] = request_data[param]

    return result
