"""澄清卡输入框的答案必须原样交给宿主（宿主 literal_text 接缝）。

背景：Hermes 自 v1.1.x 起给 ``mark_awaiting_text`` 增加 ``literal`` 关键字。
未标记 ``literal_text`` 时，宿主把用户输入的「范围内数字」当作选项序号；
官方适配器只在用户点击「其他」后才置该标记。aiduPOP 的原生澄清卡没有
「其他」按钮——输入框本身就是「自己的回答」，因此若答案是纯数字（如 "2"），
会被宿主静默改写成第 2 个选项。本组测试锁住修复：仅在宿主支持该关键字时
传 ``literal=True``，老宿主保持原调用形状不报 TypeError。
"""

from __future__ import annotations

import sys
import types
from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from hermes_lark_streaming.patching.adapter import _mark_clarify_awaiting_text


@contextmanager
def _host_mark(mark):
    """Install the lazy-import seam the wrapper actually uses."""
    tools = types.ModuleType("tools")
    tools.__path__ = []  # type: ignore[attr-defined]
    clarify_gateway = types.ModuleType("tools.clarify_gateway")
    clarify_gateway.mark_awaiting_text = mark
    tools.clarify_gateway = clarify_gateway  # type: ignore[attr-defined]
    saved = {k: sys.modules.get(k) for k in ("tools", "tools.clarify_gateway")}
    sys.modules["tools"] = tools
    sys.modules["tools.clarify_gateway"] = clarify_gateway
    try:
        yield
    finally:
        for key, mod in saved.items():
            if mod is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = mod


def test_host_with_literal_keyword_is_flagged_literal():
    """A host exposing ``literal`` must be told this is the person's own answer."""
    mark = MagicMock(return_value=True)

    def _modern(clarify_id, *, literal=False):
        return mark(clarify_id, literal=literal)

    with _host_mark(_modern):
        assert _mark_clarify_awaiting_text("cid-1") is True
    mark.assert_called_once_with("cid-1", literal=True)


def test_legacy_host_without_keyword_keeps_old_call():
    """An older host has no ``literal`` parameter; passing it would raise TypeError."""
    mark = MagicMock(return_value=True)

    def _legacy(clarify_id):
        return mark(clarify_id)

    with _host_mark(_legacy):
        assert _mark_clarify_awaiting_text("cid-2") is True
    mark.assert_called_once_with("cid-2")


def test_opaque_callable_falls_back_to_positional_call():
    """A callable whose signature cannot be read must not break clarify delivery."""

    class _Opaque:
        __signature__ = None

        def __call__(self, clarify_id):
            return ("called", clarify_id)

    with _host_mark(_Opaque()):
        assert _mark_clarify_awaiting_text("cid-3") == ("called", "cid-3")


def test_return_value_is_passed_through_for_awaiting():
    """The native path awaits the marker, so an awaitable must survive untouched."""
    sentinel = object()

    async def _async_mark(clarify_id, *, literal=False):
        return sentinel

    with _host_mark(_async_mark):
        result = _mark_clarify_awaiting_text("cid-4")
    assert result is sentinel or hasattr(result, "__await__")
    if hasattr(result, "__await__"):
        result.close()
