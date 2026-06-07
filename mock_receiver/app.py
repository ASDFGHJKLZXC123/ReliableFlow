from fastapi import FastAPI, Request

app = FastAPI(title="ReliableFlow Mock Receiver")


@app.post("/webhooks/{event_name}")
async def receive_webhook(event_name: str, request: Request) -> dict[str, object]:
    payload = await request.json()
    return {"received": True, "event": event_name, "payload": payload}

