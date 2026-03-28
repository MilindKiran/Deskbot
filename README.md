# Deskbot

A physical AI desk companion — ESP32 + OLED display + button, powered by a local LLM backend.

Press the button. Deskbot thinks. The OLED answers.
Future: talk to it.

---

## Hardware

| Component | Part | Pin |
|-----------|------|-----|
| MCU (current) | ESP32-WROOM-32 (4MB flash) | — |
| MCU (future) | ESP32-S3 XH-S3E (built-in mic) | — |
| Display | SSD1306 OLED 128×64 (I2C) | SDA=21, SCL=22 |
| Button | GPIO 0 (boot button) | INPUT_PULLUP |

---

## Architecture

```
[Button Press]
     │
     ▼
  ESP32-WROOM-32
  (WiFi + WebSocket)
     │
     ▼  JSON over WebSocket
  ┌──────────────────────────────┐
  │  Deskbot Server (FastAPI)    │
  │  ┌─────────┐  ┌───────────┐ │
  │  │   LLM   │  │  Scripts  │ │
  │  │(OpenRtr)│  │ execution/│ │
  │  └─────────┘  └───────────┘ │
  └──────────────────────────────┘
     │
     ▼  display_text + state
  OLED Display
```

### State Machine (Device)
```
DISCONNECTED → IDLE → THINKING → IDLE
                         │
                      CONFIRM → THINKING (if approved)
                              → IDLE     (if cancelled)
```

### Server Modules
```
server/
├── main.py          FastAPI app + WebSocket endpoint
├── config.py        All settings via Pydantic (loads weatherbot.env)
├── session.py       Per-device session + agentic loop
├── llm.py           Multi-provider LLM abstraction
└── script_runner.py Safe subprocess tool execution
```

---

## Quickstart

### 1. Install dependencies
```bash
cd Deskbot-agent
pip install -r requirements.txt
```

### 2. Configure environment
```bash
# Edit weatherbot.env — set your API keys
LLM_PROVIDER=openrouter
LLM_MODEL=nvidia/nemotron-3-super-120b-a12b:free
OPENROUTER_API_KEY=your_key_here
OPENWEATHER_API_KEY=your_key_here
DEFAULT_CITY=Hyderabad
```

### 3. Start the server
```bash
# From Deskbot-agent/
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000

# Or directly:
python server/main.py
```

### 4. Test without hardware
```bash
python test_chat.py
```

### 5. Flash firmware
- Edit `serverIP` in `Deskbot_firmware/src/main.cpp`
- PlatformIO → Upload (→ arrow in status bar)
- Monitor @ 115200 baud

---

## Skills

| Skill | Script | Requires |
|-------|--------|---------|
| Weather | `execution/get_weather.py` | `OPENWEATHER_API_KEY` |
| News | `execution/get_news.py` | `NEWS_API_KEY` |
| Web Search | `execution/web_research.py` | Nothing |
| Smart Home | `execution/smart_home.py` | Home Assistant |
| WhatsApp | `execution/send_whatsapp.py` | Twilio creds |
| Google Sheets | `execution/append_to_sheet.py` | Google OAuth |

### Adding a new skill
1. Create `execution/my_skill.py` — outputs JSON to stdout
2. Create `directives/my_skill.md` — describes when/how to call it
3. Restart server — auto-loaded

---

## Supported LLM Providers

| Provider | Env Variable |
|----------|-------------|
| openrouter | `OPENROUTER_API_KEY` |
| groq | `GROQ_API_KEY` |
| openai | `OPENAI_API_KEY` |
| anthropic | `ANTHROPIC_API_KEY` |
| deepseek | `DEEPSEEK_API_KEY` |
| ollama | (no key, local) |

---

## WebSocket Protocol

**Device → Server**
```json
{"type": "input",            "text": "what's the weather?"}
{"type": "confirm_response", "id": "abc123", "approved": true}
```

**Server → Device**
```json
{"type": "state",   "state": "thinking|idle|confirm|error"}
{"type": "display", "text": "Hyderabad: 28°C\nSunny"}
{"type": "speak",   "text": "It's 28 degrees and sunny."}
{"type": "confirm", "id": "abc123", "message": "Send to John?"}
```

---

## Build Status

See [BUILD_STATUS.md](BUILD_STATUS.md)
