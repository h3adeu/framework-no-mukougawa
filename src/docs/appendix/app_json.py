import json
from urllib.parse import parse_qs

ITEMS = [
    {"id": 1, "name": "Django 本", "price": 3200},
    {"id": 2, "name": "FastAPI 本", "price": 2800},
    {"id": 3, "name": "Python 入門", "price": 2400},
]


def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ["PATH_INFO"]

    if method == "GET" and path == "/api/items":
        return handle_list_items(environ, start_response)

    if method == "GET" and path.startswith("/api/items/"):
        return handle_get_item(environ, start_response, path)

    return handle_not_found(environ, start_response)


def handle_list_items(environ, start_response):
    query = parse_qs(environ.get("QUERY_STRING", ""))
    max_price = query.get("max_price", [None])[0]

    results = ITEMS
    if max_price is not None:
        try:
            max_price = int(max_price)
            results = [item for item in ITEMS if item["price"] <= max_price]
        except ValueError:
            return json_response(start_response, "400 Bad Request",
                                 {"error": "max_price must be an integer"})

    return json_response(start_response, "200 OK", {"items": results})


def handle_get_item(environ, start_response, path):
    try:
        item_id = int(path.split("/")[-1])
    except ValueError:
        return json_response(start_response, "400 Bad Request",
                             {"error": "Invalid item ID"})

    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if item is None:
        return json_response(start_response, "404 Not Found",
                             {"error": "Item not found"})

    return json_response(start_response, "200 OK", item)


def handle_not_found(environ, start_response):
    return json_response(start_response, "404 Not Found",
                         {"error": "Not found", "path": environ["PATH_INFO"]})


def json_response(start_response, status, data):
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ]
    start_response(status, headers)
    return [body]
