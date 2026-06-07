import hashlib
import hmac
import os

from fastapi import FastAPI, Request, Response

app = FastAPI(title="ReliableFlow Mock Receiver")

# Set MOCK_RECEIVER_SECRET in environment to enable signature verification.
# If not set, signature checking is skipped (for local dev without a configured secret).
_SECRET = os.environ.get("MOCK_RECEIVER_SECRET", "")


def _verify(secret: str, timestamp: str, body: bytes, header_value: str) -> bool:
    payload = timestamp.encode() + b"." + body
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header_value)


@app.get("/health/live")
async def health_live() -> Response:
    return Response(content='{"status":"ok"}', status_code=200, media_type="application/json")


@app.post("/webhooks/{event_name}")
async def receive_webhook(event_name: str, request: Request) -> Response:
    body = await request.body()
    sig_header = request.headers.get("X-ReliableFlow-Signature", "")
    timestamp = request.headers.get("X-ReliableFlow-Timestamp", "")
    delivery_id = request.headers.get("X-ReliableFlow-Delivery-Id", "")

    if _SECRET:
        if not sig_header or not timestamp:
            return Response(content="Missing signature headers", status_code=400)
        if not _verify(_SECRET, timestamp, body, sig_header):
            return Response(content="Invalid signature", status_code=400)

    import json

    try:
        payload = json.loads(body)
    except Exception:
        payload = {}

    return Response(
        content=json.dumps(
            {"received": True, "event": event_name, "delivery_id": delivery_id, "payload": payload}
        ),
        status_code=200,
        media_type="application/json",
    )
