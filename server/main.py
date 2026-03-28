"""
Deskbot Server — FastAPI + WebSocket + Agentic Loop

Run from Deskbot-agent/ directory:
    python -m uvicorn server.main:app --host 0.0.0.0 --port 8000

Or directly:
    python server/main.py
"""
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

# Add server/ to path so sibling modules import cleanly when run as a script
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from session import Session, build_system_prompt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("deskbot")

_http_client:   httpx.AsyncClient | None = None
_system_prompt: str = ""


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _http_client, _system_prompt

    _http_client   = httpx.AsyncClient(timeout=120)
    _system_prompt = build_system_prompt()

    log.info(f"LLM    : {settings.llm_provider} / {settings.llm_model}")
    log.info(f"Prompt : {len(_system_prompt)} chars loaded")

    yield

    await _http_client.aclose()


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="Deskbot", lifespan=lifespan)


# ── WebSocket endpoint ────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    log.info("Device connected")

    session = Session(ws, _http_client)
    await session.send("display", text="Ready!")
    await session.send("state",   state="idle")

    try:
        while True:
            data     = await ws.receive_json()
            msg_type = data.get("type", "")
            log.info(f"← {data}")

            if msg_type == "input":
                await session.handle_input(data.get("text", ""), _system_prompt)

            elif msg_type == "confirm_response":
                await session.handle_confirm_response(
                    data.get("id", ""),
                    data.get("approved", False),
                )

    except WebSocketDisconnect:
        log.info("Device disconnected")


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/")
def health():
    return {
        "status":   "running",
        "provider": settings.llm_provider,
        "model":    settings.llm_model,
    }


# ── Entry point ───────────────────────────────────────────────────────────────
# Run with: python -m uvicorn server.main:app --host 0.0.0.0 --port 8001
# Note: do NOT use uvicorn.run() here — on Windows, the multiprocessing `spawn`
# method re-executes this module in worker processes, causing a double-bind.
