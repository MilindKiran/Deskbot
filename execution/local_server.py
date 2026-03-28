"""
Deskbot Local Server — FastAPI + WebSocket + Agentic Loop
Run: python execution/local_server.py
"""

import asyncio
import json
import logging
import os
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import httpx
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn

_env_path = Path(__file__).parent.parent / "weatherbot.env"
load_dotenv(_env_path)

# ─── Config ──────────────────────────────────────────────────────────────────

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter")
LLM_MODEL    = os.getenv("LLM_MODEL", "mistralai/mistral-7b-instruct:free")
SERVER_HOST  = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT  = int(os.getenv("SERVER_PORT", 8000))

BASE_DIR       = Path(__file__).parent.parent
DIRECTIVES_DIR = BASE_DIR / "directives"
AGENTS_FILE    = BASE_DIR / "AGENTS.md"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("deskbot")

executor = ThreadPoolExecutor(max_workers=8)

# Persistent HTTP client — reused across all LLM calls
_http_client: Optional[httpx.AsyncClient] = None

# Cached at startup — never changes at runtime
_SYSTEM_PROMPT: str = ""

# Pending confirm futures keyed by confirm id
_confirm_futures: dict[str, asyncio.Future] = {}
_active_ws: Optional[WebSocket] = None


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _http_client, _SYSTEM_PROMPT

    _http_client = httpx.AsyncClient(timeout=120)

    agents_md  = AGENTS_FILE.read_text() if AGENTS_FILE.exists() else ""
    directives = "\n".join(
        f"--- Directive: {f.stem} ---\n{f.read_text()}\n"
        for f in sorted(DIRECTIVES_DIR.glob("*.md"))
    ) or "(no directives found)"

    _SYSTEM_PROMPT = f"""{agents_md}

=== Available Directives ===
{directives}

=== Output Rules ===
Respond with valid JSON only:
{{"action":"run_script"|"ask_confirm"|"respond","command":"python execution/script.py --arg value","confirm_message":"...","confirm_command":"...","display_text":"max 63 chars","speak_text":"spoken sentence"}}"""

    log.info(f"LLM: {LLM_PROVIDER} / {LLM_MODEL}")

    yield

    if _http_client:
        await _http_client.aclose()


app = FastAPI(title="Deskbot Server", lifespan=lifespan)


# ─── LLM helper ──────────────────────────────────────────────────────────────

async def call_llm(messages: list[dict]) -> str:
    provider = LLM_PROVIDER.lower()

    if provider == "ollama":
        resp = await _http_client.post(
            "http://localhost:11434/api/chat",
            json={"model": LLM_MODEL, "messages": messages, "stream": False},
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    elif provider in ("groq", "openai", "deepseek", "openrouter"):
        api_keys = {
            "groq":       os.getenv("GROQ_API_KEY"),
            "openai":     os.getenv("OPENAI_API_KEY"),
            "deepseek":   os.getenv("DEEPSEEK_API_KEY"),
            "openrouter": os.getenv("OPENROUTER_API_KEY"),
        }
        base_urls = {
            "groq":       "https://api.groq.com/openai/v1",
            "openai":     "https://api.openai.com/v1",
            "deepseek":   "https://api.deepseek.com/v1",
            "openrouter": "https://openrouter.ai/api/v1",
        }
        resp = await _http_client.post(
            f"{base_urls[provider]}/chat/completions",
            headers={"Authorization": f"Bearer {api_keys[provider]}"},
            json={"model": LLM_MODEL, "messages": messages},
        )
        if resp.status_code != 200:
            log.error(f"LLM error {resp.status_code}: {resp.text[:200]}")
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    elif provider == "anthropic":
        import anthropic as sdk
        client = sdk.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        system_msgs = [m["content"] for m in messages if m["role"] == "system"]
        user_msgs   = [m for m in messages if m["role"] != "system"]
        resp = client.messages.create(
            model=LLM_MODEL, max_tokens=1024,
            system="\n\n".join(system_msgs) or "You are Deskbot.",
            messages=user_msgs,
        )
        return resp.content[0].text

    raise ValueError(f"Unknown LLM provider: {provider}")


# ─── Script runner ────────────────────────────────────────────────────────────

def run_script(command: str) -> dict:
    log.info(f"  RUN: {command}")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return {"error": result.stderr.strip() or "non-zero exit"}
        return json.loads(result.stdout.strip())
    except subprocess.TimeoutExpired:
        return {"error": "script timed out"}
    except json.JSONDecodeError as e:
        return {"error": f"JSON parse error: {e}"}
    except Exception as e:
        return {"error": str(e)}


# ─── Agentic loop ─────────────────────────────────────────────────────────────

async def agentic_loop(user_request: str, ws: WebSocket) -> None:
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user",   "content": user_request},
    ]

    for _ in range(3):
        raw = await call_llm(messages)

        try:
            cleaned  = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
            response = json.loads(cleaned)
        except json.JSONDecodeError:
            await send_to_deskbot(ws, "display", {"text": raw[:63]})
            await send_to_deskbot(ws, "speak",   {"text": raw[:200]})
            return

        action = response.get("action", "respond")

        if action == "ask_confirm":
            confirm_id = str(uuid.uuid4())[:8]
            await send_to_deskbot(ws, "confirm", {
                "message": response.get("confirm_message", "Confirm?"),
                "id": confirm_id,
            })
            fut = asyncio.get_event_loop().create_future()
            _confirm_futures[confirm_id] = fut
            try:
                approved = await asyncio.wait_for(fut, timeout=60)
            except asyncio.TimeoutError:
                approved = False
            finally:
                _confirm_futures.pop(confirm_id, None)

            if approved and (cmd := response.get("confirm_command", "")):
                result = await asyncio.get_event_loop().run_in_executor(executor, run_script, cmd)
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": f"Approved. Result: {json.dumps(result)}. Give final display_text and speak_text."},
                ]
                continue
            else:
                await send_to_deskbot(ws, "display", {"text": "Cancelled."})
                await send_to_deskbot(ws, "speak",   {"text": "OK, I won't do that."})
                return

        elif action == "run_script":
            result = await asyncio.get_event_loop().run_in_executor(executor, run_script, response.get("command", ""))
            if "error" in result:
                await send_to_deskbot(ws, "display", {"text": f"Error: {result['error'][:40]}"})
                await send_to_deskbot(ws, "speak",   {"text": f"I ran into a problem: {result['error']}"})
                return
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Result: {json.dumps(result)}. Give final display_text and speak_text."},
            ]
            continue

        else:
            await send_to_deskbot(ws, "display", {"text": response.get("display_text", "Done.")})
            await send_to_deskbot(ws, "speak",   {"text": response.get("speak_text", "Done.")})
            return

    await send_to_deskbot(ws, "display", {"text": "Couldn't complete task."})


# ─── WebSocket ────────────────────────────────────────────────────────────────

async def send_to_deskbot(ws: WebSocket, msg_type: str, payload: dict) -> None:
    try:
        await ws.send_json({"type": msg_type, **payload})
    except Exception as e:
        log.warning(f"  Send failed: {e}")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    global _active_ws
    await ws.accept()
    _active_ws = ws
    log.info("Deskbot connected")
    try:
        await send_to_deskbot(ws, "display", {"text": "Ready!"})
        while True:
            data     = await ws.receive_json()
            msg_type = data.get("type", "")
            log.info(f"← {data}")
            if msg_type == "input":
                await send_to_deskbot(ws, "display", {"text": "Thinking..."})
                asyncio.create_task(agentic_loop(data.get("text", ""), ws))
            elif msg_type == "confirm_response":
                cid = data.get("id", "")
                if cid in _confirm_futures:
                    _confirm_futures[cid].set_result(data.get("approved", False))
    except WebSocketDisconnect:
        log.info("Deskbot disconnected")
        _active_ws = None


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/")
def health():
    return {"status": "running", "provider": LLM_PROVIDER, "model": LLM_MODEL}


if __name__ == "__main__":
    log.info(f"Starting Deskbot server on {SERVER_HOST}:{SERVER_PORT}")
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT, log_level="info")