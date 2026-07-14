"""framework_comparison.py の例示コードを FastAPI / Django の実体で検証。"""
from __future__ import annotations

import json

import pytest

from conftest import CH02, load_module


def test_fastapi_example_routes_and_validation():
    pytest.importorskip("fastapi")
    m = load_module(CH02 / "framework_comparison.py")
    assert hasattr(m, "app"), "fastapi がある環境では app が定義されるはず"

    # ルートが登録されている
    schema = m.app.openapi()
    assert "/users/{user_id}" in schema["paths"]
    assert "/users/" in schema["paths"]

    get_op = schema["paths"]["/users/{user_id}"]["get"]
    param_names = {p["name"] for p in get_op.get("parameters", [])}
    assert "user_id" in param_names  # パスパラメータ
    assert "name" in param_names     # クエリパラメータ

    # リクエストモデルが実際に効いていることを 422 で確認（応答スタブには依存しない）
    from fastapi.testclient import TestClient

    client = TestClient(m.app)
    assert client.get("/users/not-an-int").status_code == 422            # user_id:int
    assert client.post("/users/", json={"name": "x"}).status_code == 422  # email 必須


def test_django_example_request_access():
    pytest.importorskip("django")
    import django
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            DEBUG=True,
            ALLOWED_HOSTS=["*"],
            DATABASES={},
            INSTALLED_APPS=[],
            USE_TZ=True,
        )
        django.setup()

    from django.test import RequestFactory

    m = load_module(CH02 / "framework_comparison.py")
    rf = RequestFactory()

    # user_detail: request.GET.get / request.headers["Host"] が成立する
    get_req = rf.get("/users/1?name=Taro", HTTP_HOST="example.com")
    m.user_detail(get_req, 1)  # 例外が出なければ OK

    # create_user: json.loads(request.body) / data["name"]/data["email"] が成立する
    payload = json.dumps({"name": "Taro", "email": "taro@example.com"})
    post_req = rf.post("/users", data=payload, content_type="application/json")
    m.create_user(post_req)  # 例外が出なければ OK
