"""
src/docs-framework/part2/s4_mini_dependant.py — シグネチャ解析と依存木の最小実装

本物:
  fastapi/dependencies/utils.py — get_dependant / analyze_param
  fastapi/dependencies/models.py — Dependant
"""
from __future__ import annotations

import inspect
from typing import Annotated, Any, get_args, get_origin


class Depends:
    """依存マーカー（本物: fastapi.params.Depends）。"""

    def __init__(self, dependency: Any = None) -> None:
        self.dependency = dependency


class MiniDependant:
    """コンパイル済みシグネチャ（本物: fastapi.dependencies.models.Dependant）。"""

    def __init__(self, call: Any) -> None:
        self.call = call
        self.path_params: list[str] = []
        self.query_params: list[str] = []
        self.dependencies: list[MiniDependant] = []


def analyze(
    name: str,
    annotation: Any,
    default: Any,
    path_param_names: frozenset[str],
) -> tuple[str, Any]:
    """引数を "depends" / "path" / "query" に分類する（本物: analyze_param の核）。

    Annotated[T, Depends(f)] 形式とデフォルト値 Depends(f) 形式の両方を処理する。
    """
    dep: Depends | None = None
    typ: Any = annotation if annotation is not inspect.Parameter.empty else Any

    if get_origin(annotation) is Annotated:
        args = get_args(annotation)
        typ = args[0]
        for meta in args[1:]:
            if isinstance(meta, Depends):
                dep = meta
                break

    if dep is None and isinstance(default, Depends):
        dep = default

    if dep is not None:
        func = dep.dependency if dep.dependency is not None else typ
        return ("depends", func)

    if name in path_param_names:
        return ("path", typ)

    return ("query", typ)


def build_dependant(func: Any, path_params: frozenset[str]) -> MiniDependant:
    """シグネチャを走査し依存木を構築する（本物: get_dependant の核）。

    Depends は再帰呼び出しでサブ木に、その他は path / query リストへ振り分ける。
    起動時に一度だけ呼ばれ、結果を APIRoute.dependant に保持する。
    """
    dependant = MiniDependant(func)
    for name, param in inspect.signature(func).parameters.items():
        kind, detail = analyze(name, param.annotation, param.default, path_params)
        if kind == "depends":
            dependant.dependencies.append(build_dependant(detail, path_params))
        elif kind == "path":
            dependant.path_params.append(name)
        else:
            dependant.query_params.append(name)
    return dependant
