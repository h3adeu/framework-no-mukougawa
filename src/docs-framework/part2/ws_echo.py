import json
import time

async def application(scope, receive, send):
    if scope["type"] == "http":
        # WebSocket テスト用の HTML ページを返す
        await receive()
        html = """
<!DOCTYPE html>
<html>
<body>
<h1>WebSocket Echo Test</h1>
<input id="msg" type="text" placeholder="Type a message...">
<button onclick="sendMsg()">Send</button>
<pre id="log"></pre>
<script>
const ws = new WebSocket("ws://" + location.host + "/ws");
const log = document.getElementById("log");
ws.onopen = () => log.textContent += "Connected\\n";
ws.onmessage = (e) => log.textContent += "Received: " + e.data + "\\n";
ws.onclose = (e) => log.textContent += "Disconnected: " + e.code + "\\n";
function sendMsg() {
    const input = document.getElementById("msg");
    ws.send(JSON.stringify({message: input.value}));
    log.textContent += "Sent: " + input.value + "\\n";
    input.value = "";
}
</script>
</body>
</html>"""
        body = html.encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [
                [b"content-type", b"text/html; charset=utf-8"],
                [b"content-length", str(len(body)).encode()],
            ],
        })
        await send({"type": "http.response.body", "body": body})
        return

    if scope["type"] != "websocket":
        return

    event = await receive()
    if event["type"] != "websocket.connect":
        return

    if scope["path"] != "/ws":
        await send({"type": "websocket.close", "code": 4004})
        return

    await send({"type": "websocket.accept"})

    # ウェルカムメッセージ
    await send({
        "type": "websocket.send",
        "text": json.dumps({
            "type": "system",
            "message": "Welcome! Send a JSON message with a 'message' field.",
        }),
    })

    message_count = 0

    while True:
        event = await receive()

        if event["type"] == "websocket.receive":
            message_count += 1

            if "text" in event:
                try:
                    data = json.loads(event["text"])
                    original = data.get("message", "")
                except json.JSONDecodeError:
                    original = event["text"]

                response = {
                    "type": "echo",
                    "original": original,
                    "echo": f"Echo: {original}",
                    "message_number": message_count,
                    "timestamp": time.time(),
                }
                await send({
                    "type": "websocket.send",
                    "text": json.dumps(response),
                })

            elif "bytes" in event:
                # バイナリはそのまま返す
                await send({
                    "type": "websocket.send",
                    "bytes": event["bytes"],
                })

        elif event["type"] == "websocket.disconnect":
            print(f"Client disconnected after {message_count} messages")
            break
