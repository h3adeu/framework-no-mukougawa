from urllib.parse import parse_qs


def make_text_response(start_response, status, text):
    body = text.encode("utf-8")
    start_response(status, [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ])
    return [body]


def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")
    query_string = environ.get("QUERY_STRING", "")

    if path == "/" and method == "GET":
        return make_text_response(start_response, "200 OK", "Welcome to the top page!")

    elif path == "/greet" and method == "GET":
        params = parse_qs(query_string)
        name = params.get("name", ["World"])[0]
        return make_text_response(start_response, "200 OK", f"Hello, {name}!")

    elif path == "/about" and method == "GET":
        return make_text_response(start_response, "200 OK", "This is a WSGI application.")

    else:
        return make_text_response(start_response, "404 Not Found", f"Not Found: {path}")
