"""
src/docs-framework/part2/s6_mini_encoder.py — 再帰エンコーダとフィールドフィルタ

本物:
  fastapi/encoders.py   — jsonable_encoder / ENCODERS_BY_TYPE
  fastapi/routing.py    — serialize_response の field.serialize(include/exclude)
"""
from __future__ import annotations

import dataclasses
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

# 型 → JSON 素値への変換器（本物: ENCODERS_BY_TYPE）
ENCODERS: dict[type, Any] = {
    datetime: lambda d: d.isoformat(),
    UUID: str,
    Decimal: float,
    Enum: lambda e: e.value,
}


def mini_encode(obj: Any) -> Any:
    """任意の Python オブジェクトを JSON 化可能な素値へ再帰変換する。

    本物: fastapi.encoders.jsonable_encoder の核。
    変換順:
      1. 素値（str/int/float/bool/None）はそのまま
      2. dict / list は要素を再帰
      3. dataclass は asdict → 再帰
      4. ENCODERS に登録された型は変換器を適用
      5. 最後は vars(obj) または dict(obj) → 再帰
    """
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {mini_encode(k): mini_encode(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [mini_encode(item) for item in obj]
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return mini_encode(dataclasses.asdict(obj))
    for typ, encoder in ENCODERS.items():
        if isinstance(obj, typ):
            return encoder(obj)
    try:
        return mini_encode(vars(obj))
    except TypeError:
        return mini_encode(dict(obj))


def filter_fields(
    data: dict[str, Any],
    include: set[str] | None = None,
    exclude: set[str] | None = None,
) -> dict[str, Any]:
    """dict から include/exclude でキーを絞る。

    本物: response_field.serialize(include=..., exclude=...) の response_model フィルタ。
    response_model=UserPublic を付けると、フル User（password 入り）を返しても
    スキーマ外フィールドが落ちる仕組みの最小版。
    """
    keys = set(data.keys())
    if include is not None:
        keys &= include
    if exclude is not None:
        keys -= exclude
    return {k: data[k] for k in keys if k in data}
