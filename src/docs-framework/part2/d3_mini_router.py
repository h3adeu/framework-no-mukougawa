"""D3: converter 付きの玩具ルータ。

本物の ``django.urls`` の ``RoutePattern``／``URLResolver.resolve``／
``converters`` と並べて読むための教材。``"users/<int:user_id>/"`` のような
型付きパスを正規表現＋converter にコンパイルし、パス文字列をビューと
（型変換済みの）引数へ解決する核だけを再現する。

- ``<int:user_id>`` を ``(?P<user_id>[0-9]+)`` と converter に分ける（compile_path）
- match 時に ``to_python`` で型変換（"42" → 42）。失敗は None＝マッチせず
- reverse は ``to_url`` で逆向きに URL を組み立てる
"""
from __future__ import annotations

import re


class IntConverter:
    regex = "[0-9]+"

    def to_python(self, value):
        return int(value)

    def to_url(self, value):
        return str(value)


class StrConverter:
    regex = "[^/]+"

    def to_python(self, value):
        return value

    def to_url(self, value):
        return str(value)


CONVERTERS = {"int": IntConverter(), "str": StrConverter()}

# "<int:user_id>" や "<name>"（型省略時は str）を捕まえる。
_PARAM = re.compile(r"<(?:(?P<conv>\w+):)?(?P<name>\w+)>")


def compile_path(route):
    """型付きパスを (正規表現, {param: converter}) に変換する。"""
    converters = {}

    def replace(m):
        conv_name = m["conv"] or "str"
        converter = CONVERTERS[conv_name]
        converters[m["name"]] = converter
        return f"(?P<{m['name']}>{converter.regex})"

    pattern = "^" + _PARAM.sub(replace, route) + "$"
    return re.compile(pattern), converters


class MiniRouter:
    def __init__(self):
        self._routes = []  # (name, regex, converters, view)

    def register(self, route, view, name=None):
        regex, converters = compile_path(route)
        self._routes.append((name, regex, converters, view, route))

    def resolve(self, path):
        """path → (view, kwargs)。どれにも当たらなければ None（404）。"""
        for _name, regex, converters, view, _route in self._routes:
            match = regex.match(path)
            if not match:
                continue
            kwargs = match.groupdict()
            for key, value in kwargs.items():
                try:
                    kwargs[key] = converters[key].to_python(value)  # 型変換
                except ValueError:
                    break  # 変換失敗＝このパターンには当たらない
            else:
                return view, kwargs
        return None

    def reverse(self, name, **kwargs):
        """name と引数から URL 文字列を逆生成する（to_url）。"""
        for route_name, _regex, converters, _view, route in self._routes:
            if route_name != name:
                continue
            text = {k: converters[k].to_url(v) for k, v in kwargs.items()}
            return _PARAM.sub(lambda m: text[m["name"]], route)
        raise KeyError(name)
