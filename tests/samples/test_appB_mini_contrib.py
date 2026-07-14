"""appB_mini_contrib.py — 遅延ユーザ・セッション条件付き保存・順序依存の動作検証。"""
import pytest

from conftest import PART2, load_module

m = load_module(PART2 / "appB_mini_contrib.py")
MiniLazyUser = m.MiniLazyUser
MiniSessionMiddleware = m.MiniSessionMiddleware
MiniAuthMiddleware = m.MiniAuthMiddleware


# ---------------------------------------------------------------------------
# MiniLazyUser — 触るまで loader を呼ばない
# ---------------------------------------------------------------------------


class TestMiniLazyUser:
    def test_loader_not_called_before_access(self):
        """user に触れるまで loader は呼ばれない。"""
        calls = []

        def loader():
            calls.append(1)
            return {"username": "alice"}

        _user = MiniLazyUser(loader)
        assert calls == []

    def test_loader_called_on_first_access(self):
        """初回属性アクセスで loader が実行される。"""
        calls = []

        def loader():
            calls.append(1)
            return {"username": "alice"}

        user = MiniLazyUser(loader)
        _ = user["username"]  # 初回アクセス
        assert calls == [1]

    def test_loader_called_only_once(self):
        """2 回目以降のアクセスではキャッシュを返す（loader は 1 回だけ）。"""
        calls = []

        def loader():
            calls.append(1)
            return {"username": "alice"}

        user = MiniLazyUser(loader)
        _ = user["username"]
        _ = user["username"]
        assert len(calls) == 1

    def test_attribute_value_correct(self):
        """アクセスした属性値が loader の戻り値から取れる。"""
        user = MiniLazyUser(lambda: {"username": "bob", "is_authenticated": True})
        assert user["username"] == "bob"


# ---------------------------------------------------------------------------
# MiniSessionMiddleware — 遅延ロード・modified 時だけ Set-Cookie
# ---------------------------------------------------------------------------


class TestMiniSessionMiddleware:
    def _make_middleware(self, store=None):
        store = store if store is not None else {}
        def get_response(req):
            return {}
        return MiniSessionMiddleware(get_response, store), store

    def test_session_loaded_from_store(self):
        """既存 session_key に対応するセッションが読み込まれる。"""
        store = {"k1": {"user_id": 42}}
        mw, _ = self._make_middleware(store)
        request = {"COOKIES": {"sessionid": "k1"}}
        mw.process_request(request)
        assert request["session"]["user_id"] == 42

    def test_empty_session_when_no_cookie(self):
        """Cookie が無ければ空セッションが用意される。"""
        mw, _ = self._make_middleware()
        request = {}
        mw.process_request(request)
        assert request["session"] == {}

    def test_no_set_cookie_when_not_modified(self):
        """セッション未変更なら Set-Cookie は発行されない。"""
        mw, _ = self._make_middleware()
        request = {}
        mw.process_request(request)
        response = mw.process_response(request, {})
        assert "Set-Cookie" not in response

    def test_set_cookie_when_modified(self):
        """_session_modified = True にすると Set-Cookie が出る。"""
        mw, _ = self._make_middleware()
        request = {}
        mw.process_request(request)
        request["_session_modified"] = True
        response = mw.process_response(request, {})
        assert "Set-Cookie" in response
        assert "sessionid=" in response["Set-Cookie"]

    def test_session_saved_to_store_when_modified(self):
        """modified 時にセッション内容がストアに保存される。"""
        store = {}
        mw, _ = self._make_middleware(store)
        request = {}
        mw.process_request(request)
        request["session"]["user_id"] = 99
        request["_session_modified"] = True
        mw.process_response(request, {})
        saved = list(store.values())
        assert saved and saved[0]["user_id"] == 99


# ---------------------------------------------------------------------------
# MiniAuthMiddleware — request.user の遅延と順序依存
# ---------------------------------------------------------------------------


class TestMiniAuthMiddleware:
    _user_db = {1: {"username": "alice", "is_authenticated": True}}

    def _make_auth(self):
        def get_response(req):
            return {}
        return MiniAuthMiddleware(get_response, self._user_db)

    def test_user_is_lazy_before_session_access(self):
        """request['user'] は MiniLazyUser であり、触るまで loader は走らない。"""
        auth = self._make_auth()
        request = {"session": {}}
        auth.process_request(request)
        assert isinstance(request["user"], MiniLazyUser)

    def test_user_resolved_from_session(self):
        """session に user_id があれば対応するユーザが取れる。"""
        auth = self._make_auth()
        request = {"session": {"user_id": 1}}
        auth.process_request(request)
        assert request["user"]["username"] == "alice"

    def test_anonymous_when_no_user_id(self):
        """session に user_id がなければ anonymous ユーザになる。"""
        auth = self._make_auth()
        request = {"session": {}}
        auth.process_request(request)
        assert request["user"]["username"] == "anonymous"

    def test_raises_when_session_missing(self):
        """session が無いリクエストは RuntimeError（順序依存を要求）。"""
        auth = self._make_auth()
        request = {}  # session キーなし
        with pytest.raises(RuntimeError, match="MiniSessionMiddleware"):
            auth.process_request(request)
