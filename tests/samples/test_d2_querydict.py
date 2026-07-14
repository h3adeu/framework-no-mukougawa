"""D2: 玩具 QueryDict ＋ ミニ multipart の振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _load():
    return load_module(PART2 / "d2_querydict.py")


def test_query_keeps_all_values_last_wins_on_index():
    mod = _load()
    qd = mod.parse_query("color=red&color=blue&size=M")
    assert qd["color"] == "blue"  # 添字は最後の値
    assert qd.getlist("color") == ["red", "blue"]  # getlist は全値
    assert qd["size"] == "M"
    assert qd.getlist("missing") == []


def test_query_is_immutable_by_default():
    mod = _load()
    qd = mod.parse_query("a=1")
    try:
        qd["a"] = "2"
    except TypeError:
        pass
    else:
        raise AssertionError("immutable QueryDict allowed assignment")


def test_query_decodes_percent_and_plus():
    mod = _load()
    qd = mod.parse_query("q=hello+world&tag=a%26b")
    assert qd["q"] == "hello world"
    assert qd["tag"] == "a&b"


def test_multipart_splits_fields_and_files():
    mod = _load()
    boundary = "BOUNDARY"
    body = (
        b"--BOUNDARY\r\n"
        b'Content-Disposition: form-data; name="title"\r\n\r\n'
        b"Hello\r\n"
        b"--BOUNDARY\r\n"
        b'Content-Disposition: form-data; name="doc"; filename="a.txt"\r\n'
        b"Content-Type: text/plain\r\n\r\n"
        b"file-bytes\r\n"
        b"--BOUNDARY--\r\n"
    )
    fields, files = mod.parse_multipart(body, boundary)
    assert fields["title"] == "Hello"  # filename 無し → フィールド
    assert "title" not in files
    assert files["doc"] == ("a.txt", b"file-bytes")  # filename あり → ファイル
    assert "doc" not in fields
