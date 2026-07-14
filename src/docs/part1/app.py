from bottle import route, run

@route("/")
def index():
    return "Hello, Bottle!"

@route("/greet/<name>")
def greet(name):
    return f"Hello, {name}!"

run(host="127.0.0.1", port=8000)
