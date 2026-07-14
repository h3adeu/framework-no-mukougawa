async def application(scope, receive, send):
    if scope["type"] == "http":
        await receive()
        body = b"This server supports WebSocket at /ws"
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [[b"content-type", b"text/plain"]],
        })
        await send({"type": "http.response.body", "body": body})
        return

    if scope["type"] != "websocket":
        return

    # WebSocket の接続要求を受信
    event = await receive()
    assert event["type"] == "websocket.connect"

    # scope の内容を確認
    path = scope["path"]
    print(f"WebSocket connection request: path={path}")
    print(f"  client: {scope.get('client')}")
    print(f"  query_string: {scope.get('query_string', b'')}")

    # パスによる接続の受け入れ/拒否
    if path != "/ws":
        print(f"  Rejecting: invalid path {path}")
        await send({"type": "websocket.close", "code": 4004})
        return

    # 接続を受け入れ
    await send({"type": "websocket.accept"})
    print("  Connection accepted")

    # 接続直後にウェルカムメッセージを送信
    await send({
        "type": "websocket.send",
        "text": '{"type": "welcome", "message": "Connected to WebSocket server"}',
    })
