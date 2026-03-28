"""
Deskbot LLM abstraction — supports OpenRouter, Groq, OpenAI, DeepSeek, Anthropic, Ollama.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import httpx
from config import settings


async def call_llm(client: httpx.AsyncClient, messages: list[dict]) -> str:
    provider = settings.llm_provider.lower()

    # ── Ollama (local) ────────────────────────────────────────────────────────
    if provider == "ollama":
        resp = await client.post(
            "http://localhost:11434/api/chat",
            json={"model": settings.llm_model, "messages": messages, "stream": False},
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    # ── OpenAI-compatible APIs (Groq, OpenAI, DeepSeek, OpenRouter) ───────────
    elif provider in ("groq", "openai", "deepseek", "openrouter"):
        api_keys = {
            "groq":       settings.groq_api_key,
            "openai":     settings.openai_api_key,
            "deepseek":   settings.deepseek_api_key,
            "openrouter": settings.openrouter_api_key,
        }
        base_urls = {
            "groq":       "https://api.groq.com/openai/v1",
            "openai":     "https://api.openai.com/v1",
            "deepseek":   "https://api.deepseek.com/v1",
            "openrouter": "https://openrouter.ai/api/v1",
        }
        resp = await client.post(
            f"{base_urls[provider]}/chat/completions",
            headers={"Authorization": f"Bearer {api_keys[provider]}"},
            json={"model": settings.llm_model, "messages": messages},
        )
        if resp.status_code != 200:
            raise RuntimeError(f"LLM {resp.status_code}: {resp.text[:200]}")
        return resp.json()["choices"][0]["message"]["content"]

    # ── Anthropic SDK ─────────────────────────────────────────────────────────
    elif provider == "anthropic":
        import anthropic as sdk
        c = sdk.Anthropic(api_key=settings.anthropic_api_key)
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        user_msgs = [m for m in messages if m["role"] != "system"]
        r = c.messages.create(
            model=settings.llm_model,
            max_tokens=1024,
            system=system or "You are Deskbot.",
            messages=user_msgs,
        )
        return r.content[0].text

    raise ValueError(f"Unknown LLM provider: {provider!r}")
