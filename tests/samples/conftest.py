"""docs/source が literalinclude で参照するサンプルコードの動作検証用ヘルパ群。

- サンプルコードは一切改変せず、外部からの振る舞いを検証する（characterization test）。
- WSGI アプリ/ミドルウェア: synthetic environ で呼び出し status/headers/body を回収。
- 常駐/デモサーバ: subprocess 起動 → TCP クライアントで応答確認 → 終了。
"""
from __future__ import annotations

import contextlib
import importlib.util
import socket
import subprocess
import sys
import threading
import time
from io import BytesIO
from pathlib import Path
from wsgiref.util import setup_testing_defaults

# ---- パス定数（参照ソースの所在） ----
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "docs"
PART1 = SRC / "part1"
CH02 = PART1 / "ch02"
APPENDIX = SRC / "appendix"
# Vol.2（docs-framework）の自作サンプル（D1〜B2・付録B）の所在。
PART2 = ROOT / "src" / "docs-framework" / "part2"

HOST = "127.0.0.1"
PORT = 8000

# docs/source が literalinclude で参照する 28 ファイル（py_compile 対象）
REFERENCED_FILES = [
    PART1 / "environ_dump.py",
    PART1 / "run_environ_dump.py",
    PART1 / "hello_wsgi.py",
    PART1 / "run_hello.py",
    PART1 / "routing_wsgi.py",
    PART1 / "routing_wsgi_v2.py",
    PART1 / "json_wsgi.py",
    PART1 / "environ_debug_middleware.py",
    PART1 / "app.py",
    PART1 / "logging_middleware.py",
    PART1 / "security_headers_middleware.py",
    PART1 / "error_handling_middleware.py",
    PART1 / "accept_demo.py",
    PART1 / "recv_demo.py",
    PART1 / "minimal_server.py",
    PART1 / "server_v1.py",
    PART1 / "server_v2.py",
    PART1 / "server_v3.py",
    PART1 / "server_v4.py",
    CH02 / "socket_overview.py",
    CH02 / "socket_lifecycle.py",
    CH02 / "recv_loop.py",
    CH02 / "socket_robustness.py",
    CH02 / "framework_comparison.py",
    APPENDIX / "app_hello.py",
    APPENDIX / "app_echo.py",
    APPENDIX / "app_json.py",
    APPENDIX / "app_middleware.py",
]


def load_module(path):
    """ファイルパスからモジュールを読み込む。

    トップレベルでサーバを起動する（ブロックする）スクリプトには使わないこと。
    """
    path = Path(path)
    name = f"sample_{path.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wsgi_call(app, method="GET", path="/", query="", body=b"", extra_environ=None):
    """WSGI アプリを synthetic environ で呼び出し (status, headers, body_bytes) を返す。"""
    environ = {}
    setup_testing_defaults(environ)
    environ["REQUEST_METHOD"] = method
    environ["PATH_INFO"] = path
    environ["QUERY_STRING"] = query
    environ["CONTENT_LENGTH"] = str(len(body))
    environ["wsgi.input"] = BytesIO(body)
    if extra_environ:
        environ.update(extra_environ)

    captured = {}

    def start_response(status, headers, exc_info=None):
        captured["status"] = status
        captured["headers"] = headers

    result = app(environ, start_response)
    try:
        body_out = b"".join(result)
    finally:
        if hasattr(result, "close"):
            result.close()
    return captured["status"], captured["headers"], body_out


# ---- TCP / サーバ起動ヘルパ ----

def _listener_present(host=HOST, port=PORT):
    """8000 番で待ち受けているプロセスがあるか（connect 可能か）を確認する。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.3)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def wait_no_listener(timeout=10.0):
    """8000 番に listener が居なくなる（前のサーバが終了する）まで待つ。

    TIME_WAIT は listener ではないので connect は拒否され、bind 可能とみなせる。
    サンプルサーバ側は SO_REUSEADDR 等で TIME_WAIT 中でも bind できる。
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not _listener_present():
            return True
        time.sleep(0.1)
    return False


class ServerProc:
    """subprocess のサーバを管理し、stdout/stderr をスレッドで吸い上げる。"""

    def __init__(self, proc, ready):
        self.proc = proc
        self.ready = ready
        self._lines = []
        self._lock = threading.Lock()
        self._ev = threading.Event()
        if not ready:
            self._ev.set()
        self._threads = [
            threading.Thread(target=self._drain, args=(proc.stdout,), daemon=True),
            threading.Thread(target=self._drain, args=(proc.stderr,), daemon=True),
        ]
        for t in self._threads:
            t.start()

    def _drain(self, stream):
        for line in iter(stream.readline, ""):
            with self._lock:
                self._lines.append(line)
            if self.ready and self.ready in line:
                self._ev.set()

    def wait_ready(self, timeout):
        end = time.time() + timeout
        while time.time() < end:
            if self._ev.wait(0.1):
                return True
            if self.proc.poll() is not None:
                return self._ev.is_set()
        return self._ev.is_set()

    def text(self):
        with self._lock:
            return "".join(self._lines)

    def terminate(self):
        # 単発サーバはクライアント応答後すぐ自力終了する。SIGTERM で出力を
        # 途切れさせないよう、まず自然終了を少し待つ。
        try:
            self.proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            pass
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        for t in self._threads:
            t.join(timeout=2)


def wait_bindable(timeout=40.0):
    """SO_REUSEADDR 無しで 8000 番を bind できるまで待つ（TIME_WAIT の完全解消）。

    SO_REUSEADDR を設定しないサンプル（socket_overview.py）のために使う。
    クリーンなポートでは即座に成功する。
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((HOST, PORT))
            return True
        except OSError:
            time.sleep(0.2)
        finally:
            s.close()
    return False


@contextlib.contextmanager
def spawn_server(script, ready, cwd=None, timeout=10.0, strict_free=False):
    """サンプルサーバを subprocess 起動し、ready 行を待ってから yield する。

    strict_free=True のときは SO_REUSEADDR 無しで bind 可能になるまで待つ
    （TIME_WAIT 中でも bind できない socket_overview.py 用）。
    """
    script = Path(script)
    if strict_free:
        assert wait_bindable(40.0), "port 8000 not bindable (TIME_WAIT) before spawning server"
    else:
        assert wait_no_listener(10.0), "port 8000 still has a listener before spawning server"
    # -u: 子プロセスの stdout をアンバッファ化し readiness 行を即時に取得する
    proc = subprocess.Popen(
        [sys.executable, "-u", str(script)],
        cwd=str(cwd) if cwd else str(script.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    sp = ServerProc(proc, ready)
    try:
        if ready:
            if not sp.wait_ready(timeout):
                raise RuntimeError(f"server not ready: {script}\n{sp.text()}")
        else:
            # 起動ログが無いサーバは少し待ち、即死していないことを確認する
            time.sleep(0.4)
            if proc.poll() is not None:
                raise RuntimeError(f"server exited on startup: {script}\n{sp.text()}")
        yield sp
    finally:
        sp.terminate()


def tcp_send_recv(payload=b"", recv=True, retries=80, delay=0.05):
    """8000 番へ接続し payload を送る。recv=True なら接続クローズまで応答を読む。"""
    last = None
    for _ in range(retries):
        try:
            with socket.create_connection((HOST, PORT), timeout=3.0) as c:
                if payload:
                    c.sendall(payload)
                if not recv:
                    return b""
                c.settimeout(3.0)
                chunks = []
                while True:
                    data = c.recv(4096)
                    if not data:
                        break
                    chunks.append(data)
                return b"".join(chunks)
        except (ConnectionRefusedError, OSError) as exc:
            last = exc
            time.sleep(delay)
    raise AssertionError(f"could not interact with server on {HOST}:{PORT}: {last}")
