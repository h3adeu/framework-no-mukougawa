import json

rooms = {}

async def websocket_handler(scope, receive, send):
    event = await receive()
    if event["type"] != "websocket.connect":
        return

    # パスからルーム名を取得: /ws/chat/room1
    parts = scope["path"].strip("/").split("/")
    if len(parts) < 3:
        await send({"type": "websocket.close", "code": 4000})
        return
    room_name = parts[2]

    await send({"type": "websocket.accept"})

    # ルームに参加
    if room_name not in rooms:
        rooms[room_name] = set()
    rooms[room_name].add(send)
    member_count = len(rooms[room_name])
    print(f"[{room_name}] User joined ({member_count} online)")

    try:
        # 参加通知
        await broadcast(room_name, {
            "type": "system",
            "message": f"New user joined ({member_count} online)",
        })

        while True:
            event = await receive()

            if event["type"] == "websocket.receive":
                data = json.loads(event.get("text", "{}"))
                await broadcast(room_name, {
                    "type": "chat",
                    "message": data.get("message", ""),
                })

            elif event["type"] == "websocket.disconnect":
                print(f"[{room_name}] User disconnected (code: {event.get('code')})")
                break

    except Exception as e:
        print(f"[{room_name}] Error: {e}")

    finally:
        # どのような終了でも必ずルームから退出
        rooms.get(room_name, set()).discard(send)
        remaining = len(rooms.get(room_name, set()))
        if remaining == 0:
            rooms.pop(room_name, None)
            print(f"[{room_name}] Room closed")
        else:
            print(f"[{room_name}] User left ({remaining} online)")
            await broadcast(room_name, {
                "type": "system",
                "message": f"User left ({remaining} online)",
            })


async def broadcast(room_name, message):
    text = json.dumps(message)
    disconnected = set()
    for client_send in rooms.get(room_name, set()):
        try:
            await client_send({"type": "websocket.send", "text": text})
        except Exception:
            disconnected.add(client_send)
    for s in disconnected:
        rooms.get(room_name, set()).discard(s)
