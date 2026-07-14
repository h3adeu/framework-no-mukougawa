import json
from urllib.parse import parse_qs


USERS = {
    1: {"id": 1, "name": "Taro Yamada", "email": "taro@example.com"},
    2: {"id": 2, "name": "Hanako Sato", "email": "hanako@example.com"},
    3: {"id": 3, "name": "Jiro Suzuki", "email": "jiro@example.com"},
}


def json_response(start_response, status, data):
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    start_response(status, [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ])
    return [body]


def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")

    if path == "/users" and method == "GET":
        user_list = list(USERS.values())
        return json_response(start_response, "200 OK", user_list)

    elif path.startswith("/users/") and method == "GET":
        try:
            user_id = int(path.split("/")[2])
        except (IndexError, ValueError):
            return json_response(
                start_response,
                "400 Bad Request",
                {"error": "Invalid user ID"},
            )
        user = USERS.get(user_id)
        if user is None:
            return json_response(
                start_response,
                "404 Not Found",
                {"error": f"User {user_id} not found"},
            )
        return json_response(start_response, "200 OK", user)

    elif path == "/users" and method == "POST":
        content_length = int(environ.get("CONTENT_LENGTH", "0") or "0")
        body = environ["wsgi.input"].read(content_length)
        try:
            data = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return json_response(
                start_response,
                "400 Bad Request",
                {"error": "Invalid JSON"},
            )
        new_id = max(USERS.keys()) + 1
        new_user = {"id": new_id, "name": data.get("name", ""), "email": data.get("email", "")}
        USERS[new_id] = new_user
        return json_response(start_response, "201 Created", new_user)

    else:
        return json_response(
            start_response,
            "404 Not Found",
            {"error": f"Not Found: {path}"},
        )
