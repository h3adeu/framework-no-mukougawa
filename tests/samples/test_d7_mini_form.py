"""D7: メタクラス収集 + full_clean のミニフォームの振る舞い検証。"""
from __future__ import annotations

from conftest import PART2, load_module


def _mod():
    return load_module(PART2 / "d7_mini_form.py")


def _contact_form_cls(mod):
    """name(CharField) と age(IntegerField) を宣言したフォームを動的に作る。"""
    return mod.MiniFormMeta(
        "ContactForm",
        (mod.MiniForm,),
        {"name": mod.CharField(), "age": mod.IntegerField()},
    )


def test_metaclass_collects_fields_as_dict():
    mod = _mod()
    Form = _contact_form_cls(mod)
    # ① クラス本体への「ただの代入」が declared_fields 辞書になる。
    assert list(Form.declared_fields) == ["name", "age"]
    # 代入したフィールドはクラス属性からは消えている（attrs から pop された）。
    assert not hasattr(Form, "name")


def test_valid_data_cleans_and_converts_types():
    mod = _mod()
    Form = _contact_form_cls(mod)
    form = Form({"name": "  Ada ", "age": "42"})
    assert form.is_valid() is True
    # CharField は strip、IntegerField は生文字列を int へ変換する。
    assert form.cleaned_data == {"name": "Ada", "age": 42}
    assert isinstance(form.cleaned_data["age"], int)


def test_missing_required_collects_field_error():
    mod = _mod()
    Form = _contact_form_cls(mod)
    form = Form({"name": "", "age": "1"})
    assert form.is_valid() is False
    assert "name" in form._errors
    # 検証に失敗したフィールドは cleaned_data に入らない。
    assert "name" not in form.cleaned_data


def test_invalid_int_collects_field_error():
    mod = _mod()
    Form = _contact_form_cls(mod)
    form = Form({"name": "Ada", "age": "twelve"})
    assert form.is_valid() is False
    assert "age" in form._errors


def test_clean_field_hook_overrides_cleaned_data():
    mod = _mod()

    class UpperForm(mod.MiniForm, metaclass=mod.MiniFormMeta):
        name = mod.CharField()

        def clean_name(self):
            # ③ clean_<name> フックは to_python 済みの値を読んで上書きできる。
            return self.cleaned_data["name"].upper()

    form = UpperForm({"name": "ada"})
    assert form.is_valid() is True
    assert form.cleaned_data["name"] == "ADA"


def test_form_clean_cross_field_error_goes_to_all():
    mod = _mod()

    class RangeForm(mod.MiniForm, metaclass=mod.MiniFormMeta):
        low = mod.IntegerField()
        high = mod.IntegerField()

        def clean(self):
            if self.cleaned_data.get("low", 0) > self.cleaned_data.get("high", 0):
                raise mod.ValidationError("low は high 以下にしてください。")
            return self.cleaned_data

    form = RangeForm({"low": "5", "high": "3"})
    assert form.is_valid() is False
    # フィールド横断の clean() エラーは __all__（非フィールドエラー）へ溜まる。
    assert "__all__" in form._errors


def test_validation_is_lazy_and_runs_once():
    mod = _mod()
    Form = _contact_form_cls(mod)
    form = Form({"name": "Ada", "age": "1"})
    # ② is_valid を呼ぶまで検証は走らない。
    assert form._errors is None
    assert form.is_valid() is True
    first = form.cleaned_data
    # 2 度目の is_valid は full_clean を再実行しない（同じ cleaned_data オブジェクト）。
    assert form.is_valid() is True
    assert form.cleaned_data is first
