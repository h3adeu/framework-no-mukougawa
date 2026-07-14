"""s6_mini_encoder.py — 再帰エンコーダとフィールドフィルタの動作検証。"""
import dataclasses
from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from conftest import PART2, load_module

m = load_module(PART2 / "s6_mini_encoder.py")
mini_encode = m.mini_encode
filter_fields = m.filter_fields


# ---------------------------------------------------------------------------
# mini_encode — 再帰エンコード
# ---------------------------------------------------------------------------


class TestMiniEncode:
    def test_primitives_pass_through(self):
        assert mini_encode("hello") == "hello"
        assert mini_encode(42) == 42
        assert mini_encode(None) is None
        assert mini_encode(True) is True

    def test_datetime_to_isoformat(self):
        dt = datetime(2026, 1, 1, 12, 0, 0)
        assert mini_encode(dt) == "2026-01-01T12:00:00"

    def test_uuid_to_str(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        assert mini_encode(uid) == "12345678-1234-5678-1234-567812345678"

    def test_decimal_to_float(self):
        assert mini_encode(Decimal("3.14")) == 3.14

    def test_enum_to_value(self):
        class Color(Enum):
            RED = "red"

        assert mini_encode(Color.RED) == "red"

    def test_dict_recursive(self):
        dt = datetime(2026, 6, 1)
        result = mini_encode({"ts": dt, "n": 1})
        assert result == {"ts": "2026-06-01T00:00:00", "n": 1}

    def test_list_recursive(self):
        result = mini_encode([UUID("12345678-1234-5678-1234-567812345678"), 1])
        assert result[0] == "12345678-1234-5678-1234-567812345678"
        assert result[1] == 1

    def test_dataclass_encoded(self):
        @dataclasses.dataclass
        class Item:
            name: str
            created_at: datetime

        item = Item(name="x", created_at=datetime(2026, 1, 1))
        result = mini_encode(item)
        assert result == {"name": "x", "created_at": "2026-01-01T00:00:00"}

    def test_nested_dict_with_uuid(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        result = mini_encode({"meta": {"id": uid}})
        assert result == {"meta": {"id": "12345678-1234-5678-1234-567812345678"}}


# ---------------------------------------------------------------------------
# filter_fields — response_model フィルタ
# ---------------------------------------------------------------------------


class TestFilterFields:
    def test_exclude_removes_field(self):
        data = {"name": "Alice", "password": "secret", "email": "a@b.com"}
        result = filter_fields(data, exclude={"password"})
        assert "password" not in result
        assert result["name"] == "Alice"
        assert result["email"] == "a@b.com"

    def test_include_keeps_only_specified(self):
        data = {"name": "Alice", "password": "secret", "email": "a@b.com"}
        result = filter_fields(data, include={"name", "email"})
        assert set(result.keys()) == {"name", "email"}

    def test_no_filter_returns_all(self):
        data = {"a": 1, "b": 2}
        assert filter_fields(data) == {"a": 1, "b": 2}

    def test_include_and_exclude_combined(self):
        data = {"a": 1, "b": 2, "c": 3}
        result = filter_fields(data, include={"a", "b"}, exclude={"b"})
        assert result == {"a": 1}
