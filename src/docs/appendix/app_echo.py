def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ["PATH_INFO"]
    query = environ.get("QUERY_STRING", "")
    body = f"Method: {method}\nPath: {path}\nQuery: {query}\n"

    status = "200 OK"
    headers = [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(body.encode("utf-8")))),
    ]
    start_response(status, headers)
    return [body.encode("utf-8")]
