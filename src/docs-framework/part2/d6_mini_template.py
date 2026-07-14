"""D6: 変数展開 ＋ autoescape だけのミニテンプレート。

本物の ``django.template`` の ``Lexer``（``tag_re`` 分割）・
``VariableNode.render`` → ``render_value_in_context`` → ``conditional_escape``・
``SafeString``/``mark_safe`` と並べて読むための教材。背骨 3 点に絞る。

  ① パースは1回・描画は何度でも（``__init__`` で nodelist 化、``render`` は再利用）
  ② 出力は必ず ``conditional_escape`` を通る（autoescape 既定 True＝危険側に倒れない）
  ③ ``mark_safe``（＝``SafeStr``）だけが素通しを許す（``__html__`` 規約）

BLOCK タグ ``{% %}``・フィルタ・継承は作らない（背骨に絞る）。
"""
from __future__ import annotations

import re


class SafeStr(str):
    """``__html__`` を持つ str サブクラス（本物 SafeString の最小版）。"""

    def __html__(self):
        return self


def mark_safe(s):
    """「もうエスケープ済み」と宣言して素通しさせる印。"""
    if hasattr(s, "__html__"):
        return s
    return SafeStr(s)


def escape(text):
    """常にエスケープする（本物 utils/html.escape の最小版）。"""
    s = str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )


def conditional_escape(text):
    """既に safe（``__html__`` 持ち）なら素通し、さもなくば escape。"""
    if hasattr(text, "__html__"):
        return text.__html__()
    return escape(text)


_VAR = re.compile(r"({{.*?}})")


class MiniTemplate:
    def __init__(self, source):
        # パースは __init__ で1回だけ。nodelist は (kind, value) のリスト。
        self.nodelist = []
        for piece in _VAR.split(source):
            if piece.startswith("{{") and piece.endswith("}}"):
                self.nodelist.append(("var", piece[2:-2].strip()))
            elif piece:
                self.nodelist.append(("text", piece))

    def render(self, context, autoescape=True):
        # 描画は何度でも呼べる。出力は autoescape 時に conditional_escape を通る。
        out = []
        for kind, value in self.nodelist:
            if kind == "text":
                out.append(value)
            else:  # var
                resolved = context[value]
                out.append(conditional_escape(resolved) if autoescape else str(resolved))
        return "".join(out)
