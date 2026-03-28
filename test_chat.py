"""
test_chat.py — Test Deskbot server from your terminal (no ESP32 needed).
Run the server first:  python execution/local_server.py
Then run this script:  python test_chat.py
"""

import asyncio
import json
import websockets


async def chat():
    uri = "ws://localhost:8001/ws"
    print("Connecting to Deskbot server...")
    async with websockets.connect(uri) as ws:
        print("Connected! Type your message (e.g. 'What's the weather in Hyderabad?')\n")

        async def listen():
            while True:
                try:
                    msg = await ws.recv()
                    data = json.loads(msg)
                    msg_type = data.get("type", "")
                    if msg_type == "display":
                        print(f"\n[DISPLAY] {data.get('text', '')}")
                    elif msg_type == "speak":
                        print(f"[SPEAK  ] {data.get('text', '')}")
                    elif msg_type == "confirm":
                        print(f"\n[CONFIRM] {data.get('message', '')} (id: {data.get('id')})")
                        answer = input("Approve? (y/n): ").strip().lower()
                        await ws.send(json.dumps({
                            "type":     "confirm_response",
                            "id":       data.get("id"),
                            "approved": answer == "y",
                        }))
                    elif msg_type == "status":
                        print(f"[STATUS ] {data.get('text', '')}")
                except websockets.ConnectionClosed:
                    print("Server closed connection.")
                    break

        listen_task = asyncio.create_task(listen())

        while True:
            text = await asyncio.get_event_loop().run_in_executor(None, input, "\nYou: ")
            if text.lower() in ("exit", "quit"):
                break
            await ws.send(json.dumps({"type": "input", "text": text}))

        listen_task.cancel()


if __name__ == "__main__":
    asyncio.run(chat())
