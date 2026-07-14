import json
from router import Router
from helpers import read_body, send_json, send_error

app = Router()

USERS = {
    1: {"id": 1, "name": "Taro Yamada", "email": "taro@example.com"},
    2: {"id": 2, "name": "Hanako Sato", "email": "hanako@example.com"},
}


@app.get("/")
async def index(scope, receive, send):
    await receive()
    await send_json(send, {"message": "Welcome to the ASGI app!"})


@app.get("/users")
async def user_list(scope, receive, send):
    await receive()
    await send_json(send, list(USERS.values()))


@app.get("/users/{user_id}")
async def user_detail(scope, receive, send, user_id):
    await receive()
    try:
        uid = int(user_id)
    except ValueError:
        await send_error(send, 400, "Invalid user ID")
        return
    user = USERS.get(uid)
    if not user:
        await send_error(send, 404, f"User {uid} not found")
        return
    await send_json(send, user)


@app.post("/users")
async def user_create(scope, receive, send):
    body = await read_body(receive)

    content_type = ""
    for name, value in scope.get("headers", []):
        if name == b"content-type":
            content_type = value.decode("latin-1")
            break

    if "application/json" not in content_type:
        await send_error(send, 400, "Content-Type must be application/json")
        return

    try:
        data = json.loads(body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        await send_error(send, 400, f"Invalid JSON: {e}")
        return

    new_id = max(USERS.keys()) + 1 if USERS else 1
    new_user = {"id": new_id, "name": data.get("name", ""), "email": data.get("email", "")}
    USERS[new_id] = new_user
    await send_json(send, new_user, status=201)


@app.delete("/users/{user_id}")
async def user_delete(scope, receive, send, user_id):
    await receive()
    try:
        uid = int(user_id)
    except ValueError:
        await send_error(send, 400, "Invalid user ID")
        return
    if uid not in USERS:
        await send_error(send, 404, f"User {uid} not found")
        return
    deleted = USERS.pop(uid)
    await send_json(send, {"deleted": deleted})
