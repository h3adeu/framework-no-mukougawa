"""フレームワークが隠しているもの — Django と FastAPI の request / body 処理"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from django.http import HttpRequest


# [django-request]
def user_detail(request: "HttpRequest", user_id: int) -> Any:
    if request.method == "GET":
        ...
    name = request.GET.get("name", "")
    host = request.headers["Host"]
# [/django-request]


# [django-body]
def create_user(request: "HttpRequest") -> Any:
    data = json.loads(request.body)
    name = data["name"]
    email = data["email"]
    ...
# [/django-body]


try:
    from fastapi import FastAPI
    from pydantic import BaseModel

    app = FastAPI()

    # [fastapi-request]
    @app.get("/users/{user_id}")
    async def user_detail_fastapi(user_id: int, name: str = "") -> dict:
        ...
    # [/fastapi-request]

    # [fastapi-body]
    class UserCreate(BaseModel):
        name: str
        email: str

    @app.post("/users/")
    async def create_user_fastapi(user: UserCreate) -> dict:
        print(user.name, user.email)
        ...
    # [/fastapi-body]

except ImportError:
    pass
