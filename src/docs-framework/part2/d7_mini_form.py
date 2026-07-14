"""D7: メタクラスでフィールドを集め、full_clean で検証するミニフォーム。

本物の ``django.forms`` の ``DeclarativeFieldsMetaclass.__new__``・
``BaseForm.full_clean`` → ``_clean_fields`` → ``_clean_form``・
``Field.clean``（``to_python`` → ``validate``）と並べて読むための教材。
背骨 3 点に絞る。

  ① クラス本体への「ただの代入」をメタクラスが declared_fields 辞書に集める
  ② 検証は遅延し、一度だけ（is_valid の最初の呼び出しで full_clean）
  ③ 検証順は field.clean → clean_<name> 上書き → フォーム全体 clean()

widget 描画・ModelForm・formset・run_validators は作らない（背骨に絞る）。
"""
from __future__ import annotations


class ValidationError(Exception):
    """検証失敗を表す最小の例外（本物 ``django.core.exceptions.ValidationError`` の代役）。"""


class Field:
    def __init__(self, required=True):
        self.required = required

    def clean(self, value):
        # 本物 Field.clean と同じ流れ（run_validators は省略）。
        value = self.to_python(value)
        self.validate(value)
        return value

    def to_python(self, value):
        return value

    def validate(self, value):
        if self.required and value in (None, ""):
            raise ValidationError("この項目は必須です。")


class CharField(Field):
    def to_python(self, value):
        return "" if value is None else str(value).strip()


class IntegerField(Field):
    def to_python(self, value):
        # 生文字列を Python の int に変換する。空は None、変換失敗は検証エラー。
        if value in (None, ""):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError("整数を入力してください。")


class MiniFormMeta(type):
    def __new__(mcs, name, bases, attrs):
        # クラス本体の attrs から Field インスタンスだけを pop し、定義順 dict に集める。
        declared = {
            key: attrs.pop(key)
            for key, value in list(attrs.items())
            if isinstance(value, Field)
        }
        new_class = super().__new__(mcs, name, bases, attrs)
        new_class.declared_fields = declared
        return new_class


class MiniForm(metaclass=MiniFormMeta):
    declared_fields: dict = {}

    def __init__(self, data):
        self.data = data
        self.fields = dict(self.declared_fields)  # クラス共有の定義をインスタンスへ複製
        self._errors = None

    def is_valid(self):
        # 検証は遅延・一度だけ。_errors が未計算のときだけ full_clean を走らせる。
        if self._errors is None:
            self.full_clean()
        return not self._errors

    def add_error(self, name, message):
        self._errors.setdefault(name, []).append(message)
        self.cleaned_data.pop(name, None)  # 失敗したフィールドは cleaned_data から外す

    def full_clean(self):
        self._errors = {}
        self.cleaned_data = {}
        self._clean_fields()
        self._clean_form()

    def _clean_fields(self):
        for name, field in self.fields.items():
            try:
                self.cleaned_data[name] = field.clean(self.data.get(name))
                if hasattr(self, "clean_%s" % name):  # clean_<name> フックがあれば上書き
                    self.cleaned_data[name] = getattr(self, "clean_%s" % name)()
            except ValidationError as e:
                self.add_error(name, str(e))

    def _clean_form(self):
        try:
            self.clean()  # フィールド横断の検証。エラーは __all__ へ。
        except ValidationError as e:
            self.add_error("__all__", str(e))

    def clean(self):
        return self.cleaned_data
