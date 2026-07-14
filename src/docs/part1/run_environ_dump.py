from wsgiref.simple_server import make_server
from environ_dump import application

server = make_server("127.0.0.1", 8000, application)
print("Serving on http://127.0.0.1:8000")
server.serve_forever()
