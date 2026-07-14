def application(environ, start_response):
    lines = []
    for key in sorted(environ):
        value = environ[key]
        lines.append(f"{key}: {value!r}")
    body = "\n".join(lines)

    start_response("200 OK", [
        ("Content-Type", "text/plain; charset=utf-8"),
    ])
    return [body.encode("utf-8")]
