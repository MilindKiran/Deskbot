"""
Deskbot Session — per-device WebSocket session with state machine + agentic loop.
One Session instance per connected device.
"""
import asyncio
import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

log = logging.getLogger("deskbot.session")

_BASE_DIR   = Path(__file__).parent.parent
_DIRECTIVES = _BASE_DIR / "directives"
_AGENTS_MD  = _BASE_DIR / "AGENTS.md"

_executor = ThreadPoolExecutor(max_workers=4)


def build_system_prompt() -> str:
    """Assemble system prompt from AGENTS.md + all directive files. Called once at startup."""
    agents_md = _AGENTS_MD.read_text(encoding="utf-8") if _AGENTS_MD.exists() else ""
    directives = "\n".join(
        f"--- Directive: {f.stem} ---\n{f.read_text(encoding='utf-8')}\n"
        for f in sorted(_DIRECTIVES.glob("*.md"))
    ) or "(no directives found)"
    return f"{agents_md}\n\n=== Available Skills / Directives ===\n{directives}"


class Session:
    """Manages one device connection: sends messages, runs agentic loop."""

    def __init__(self, ws, http_client: httpx.AsyncClient):
        self.ws   = ws
        self.http = http_client
        self._confirm_futures: dict[str, asyncio.Future] = {}

    # ── Outbound helpers ──────────────────────────────────────────────────────

    async def send(self, msg_type: str, **kwargs) -> None:
        try:
            await self.ws.send_json({"type": msg_type, **kwargs})
        except Exception as e:
            log.warning(f"send({msg_type}) failed: {e}")

    # ── Inbound handlers ──────────────────────────────────────────────────────

    async def handle_input(self, text: str, system_prompt: str) -> None:
        """Called when device sends a text input. Fires agentic loop as a background task."""
        await self.send("state", state="thinking")
        await self.send("display", text="Thinking...")
        asyncio.create_task(self._agentic_loop(text, system_prompt))

    async def handle_confirm_response(self, confirm_id: str, approved: bool) -> None:
        """Called when device confirms/rejects a pending action."""
        fut = self._confirm_futures.get(confirm_id)
        if fut and not fut.done():
            fut.set_result(approved)

    # ── Agentic loop ──────────────────────────────────────────────────────────

    async def _agentic_loop(self, user_request: str, system_prompt: str) -> None:
        """LLM → parse action → run script / confirm / respond. Max 3 rounds."""
        # Import here to avoid circular import if session.py is imported before sys.path is set
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        from llm import call_llm
        from script_runner import run_script

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_request},
        ]

        for round_num in range(3):
            log.info(f"LLM round {round_num + 1}")
            try:
                raw = await call_llm(self.http, messages)
            except Exception as e:
                log.error(f"LLM call failed: {e}")
                await self.send("display", text=f"LLM error: {str(e)[:40]}")
                await self.send("state",   state="idle")
                return

            # Parse JSON — strip markdown fences if present
            try:
                cleaned  = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
                response = json.loads(cleaned)
            except json.JSONDecodeError:
                log.warning(f"LLM returned non-JSON: {raw[:100]}")
                await self.send("display", text=raw[:63])
                await self.send("speak",   text=raw[:200])
                await self.send("state",   state="idle")
                return

            action = response.get("action", "respond")
            log.info(f"  action={action}")

            # ── ask_confirm ───────────────────────────────────────────────────
            if action == "ask_confirm":
                cid = str(uuid.uuid4())[:8]
                await self.send("state",   state="confirm")
                await self.send("confirm",
                                id=cid,
                                message=response.get("confirm_message", "Confirm?"))

                fut = asyncio.get_event_loop().create_future()
                self._confirm_futures[cid] = fut
                try:
                    approved = await asyncio.wait_for(fut, timeout=60)
                except asyncio.TimeoutError:
                    approved = False
                finally:
                    self._confirm_futures.pop(cid, None)

                if approved and (cmd := response.get("confirm_command", "")):
                    result = await asyncio.get_event_loop().run_in_executor(
                        _executor, run_script, cmd
                    )
                    messages += [
                        {"role": "assistant", "content": raw},
                        {"role": "user",      "content": (
                            f"User approved. Script result: {json.dumps(result)}. "
                            "Now give the final display_text and speak_text."
                        )},
                    ]
                    await self.send("state", state="thinking")
                    continue
                else:
                    await self.send("display", text="Cancelled.")
                    await self.send("speak",   text="OK, I won't do that.")
                    await self.send("state",   state="idle")
                    return

            # ── run_script ────────────────────────────────────────────────────
            elif action == "run_script":
                cmd    = response.get("command", "")
                result = await asyncio.get_event_loop().run_in_executor(
                    _executor, run_script, cmd
                )
                if "error" in result:
                    err = result["error"]
                    await self.send("display", text=f"Error: {err[:40]}")
                    await self.send("speak",   text=f"I ran into a problem: {err}")
                    await self.send("state",   state="idle")
                    return
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user",      "content": (
                        f"Script result: {json.dumps(result)}. "
                        "Now give the final display_text and speak_text."
                    )},
                ]
                continue

            # ── respond (default) ─────────────────────────────────────────────
            else:
                await self.send("display", text=response.get("display_text", "Done."))
                await self.send("speak",   text=response.get("speak_text",   "Done."))
                await self.send("state",   state="idle")
                return

        # Max rounds exceeded
        await self.send("display", text="Couldn't complete.")
        await self.send("speak",   text="Sorry, I couldn't complete that task.")
        await self.send("state",   state="idle")
