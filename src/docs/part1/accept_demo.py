import socket

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 8000))
server.listen(5)
print("Waiting for connection on 127.0.0.1:8000 ...")

client_conn, client_addr = server.accept()
print(f"Connected by {client_addr}")

client_conn.close()
server.close()
print("Done.")
