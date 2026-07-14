"""b2_mini_bridge.py — スレッド移動とガード通過の動作検証。"""
import asyncio
import threading

import pytest

from conftest import PART2, load_module

m = load_module(PART2 / "b2_mini_bridge.py")
mini_sync_to_async = m.mini_sync_to_async
mini_async_to_sync = m.mini_async_to_sync
async_unsafe_op = m.async_unsafe_op


# ---------------------------------------------------------------------------
# mini_sync_to_async — 同期関数は別スレッドで走る
# ---------------------------------------------------------------------------


class TestMiniSyncToAsync:
    def test_runs_in_different_thread(self):
        """sync_to_async は呼び出し元とは異なるスレッドで同期関数を実行する。"""
        main_thread_id = threading.get_ident()

        async def run():
            worker_id = await mini_sync_to_async(threading.get_ident)()
            return worker_id

        worker_id = asyncio.run(run())
        assert worker_id != main_thread_id

    def test_return_value_propagated(self):
        """sync 関数の戻り値が async 側に正しく伝播する。"""
        def double(x):
            return x * 2

        result = asyncio.run(mini_sync_to_async(double)(21))
        assert result == 42

    def test_consistent_thread_for_sequential_calls(self):
        """固定 executor なので複数回呼んでもスレッド ID が同じ（1スレッド）。"""
        async def run():
            id1 = await mini_sync_to_async(threading.get_ident)()
            id2 = await mini_sync_to_async(threading.get_ident)()
            return id1, id2

        id1, id2 = asyncio.run(run())
        assert id1 == id2


# ---------------------------------------------------------------------------
# async_unsafe_op — 生 async から呼ぶと落ちる
# ---------------------------------------------------------------------------


class TestAsyncUnsafeOp:
    def test_passes_in_sync_context(self):
        """同期コンテキスト（ループなし）では通過する。"""
        result = async_unsafe_op()
        assert result == "ok"

    def test_raises_in_async_context(self):
        """実行中ループのあるスレッドから呼ぶと RuntimeError が上がる。"""
        async def run():
            return async_unsafe_op()

        with pytest.raises(RuntimeError, match="SynchronousOnlyOperation"):
            asyncio.run(run())

    def test_passes_via_sync_to_async(self):
        """sync_to_async で包むと「実行中ループの無いスレッド」で走り、ガードを通過する。
        これが SynchronousOnlyOperation 回避の本質。"""
        async def run():
            return await mini_sync_to_async(async_unsafe_op)()

        result = asyncio.run(run())
        assert result == "ok"


# ---------------------------------------------------------------------------
# mini_async_to_sync — 非同期関数を同期から呼ぶ
# ---------------------------------------------------------------------------


class TestMiniAsyncToSync:
    def test_sync_can_call_async(self):
        """同期文脈から async 関数を呼べる。"""
        async def triple(x):
            return x * 3

        result = mini_async_to_sync(triple)(7)
        assert result == 21

    def test_raises_when_loop_already_running(self):
        """実行中ループのスレッドから async_to_sync を呼ぶと RuntimeError。
        「just await directly」——ループが自分自身を待つデッドロックを防ぐ。"""
        async def run():
            return mini_async_to_sync(asyncio.sleep)(0)

        with pytest.raises(RuntimeError, match="直接 await"):
            asyncio.run(run())
