"""参照される 26 ファイル全件が構文的に正しいことを py_compile で保証する。"""
from __future__ import annotations

import py_compile

import pytest

from conftest import REFERENCED_FILES, ROOT


@pytest.mark.parametrize(
    "path",
    REFERENCED_FILES,
    ids=[str(p.relative_to(ROOT)) for p in REFERENCED_FILES],
)
def test_py_compile(path):
    assert path.is_file(), f"参照ファイルが存在しない: {path}"
    py_compile.compile(str(path), doraise=True)
