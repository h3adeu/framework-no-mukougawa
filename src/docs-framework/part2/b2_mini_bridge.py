"""
src/docs-framework/part2/b2_mini_bridge.py — スレッド移動とガード通過

本物:
  asgiref/sync.py              — SyncToAsync / AsyncToSync / ThreadSensitiveContext
  django/utils/asyncio.py      — async_unsafe / SynchronousOnlyOperation
  starlette/concurrency.py     — run_in_threadpool (anyio.to_thread.run_sync)

対照のねらい:
  ① 同期関数は別スレッドで走る（スレッド ID が変わる）
  ② 生 async から async_unsafe_op() を呼ぶと RuntimeError
  ③ mini_sync_to_async で包むと「実行中ループの無いスレッド」で走り、ガードを通過する
"""
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor


# クラスレベルで1つの固定スレッドを持つ（本物: SyncToAsync.single_thread_executor）
_executor = ThreadPoolExecutor(max_workers=1)


def mini_sync_to_async(func):
    """同期関数を固定1スレッドで実行する async ラッパ。

    本物: SyncToAsync.__call__ の thread_sensitive カスケード末尾（single_thread_executor）。
    context 伝播・ThreadSensitiveContext の per-context 選択は省略。
    """
    async def wrapper(*args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            _executor,
            lambda: func(*args, **kwargs),
        )
    return wrapper


def mini_async_to_sync(coro_func):
    """非同期関数を同期から呼ぶラッパ。新イベントループを立てて回す。

    本物: AsyncToSync.__call__ の「親ループ無し→新ループ」枝。
    call_soon_threadsafe によるループ bounce・CurrentThreadExecutor は省略。
    """
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
            raise RuntimeError(
                "実行中のイベントループが見つかりました。"
                "async の中では async_to_sync でなく直接 await してください。"
            )
        except RuntimeError as e:
            if "実行中" in str(e):
                raise
        return asyncio.run(coro_func(*args, **kwargs))
    return wrapper


def async_unsafe_op():
    """実行中ループがあれば RuntimeError を送出する。

    本物: django/utils/asyncio.py の async_unsafe デコレータの核。
    Django はこれで ORM 操作を保護し、SynchronousOnlyOperation を投げる。
    ここでは簡略化して RuntimeError を直接使う。
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass  # ループなし = 安全なスレッド → 通過
    else:
        raise RuntimeError(
            "実行中のイベントループがあるスレッドから同期操作を呼びました。"
            "sync_to_async で包んでください（本物: SynchronousOnlyOperation）。"
        )
    return "ok"
