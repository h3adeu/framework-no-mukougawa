import socket

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 8000))
server.listen(5)
print("Serving on 127.0.0.1:8000 ...")

client_conn, client_addr = server.accept()
data = client_conn.recv(4096)
print(data.decode("utf-8"))

body = "Hello from raw socket!"
response = (
    "HTTP/1.1 200 OK\r\n"
    f"Content-Type: text/plain\r\n"
    f"Content-Length: {len(body.encode('utf-8'))}\r\n"
    "\r\n"
    f"{body}"
)
client_conn.sendall(response.encode("utf-8"))
client_conn.close()
server.close()
