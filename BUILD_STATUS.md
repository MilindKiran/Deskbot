# Deskbot — Build Status

> Fast context retrieval file. Update this after every session.
> Last updated: 2026-03-28 | Active phase: **Phase 2 — Firmware + Modular Server**

---

## Hardware Inventory

| Part | Model | Notes |
|------|-------|-------|
| MCU (active) | ESP32-S3 XH-S3E | Board: esp32-s3-devkitc-1 in PlatformIO |
| MCU (shelved) | ESP32-WROOM-32 | Set aside — S3 is better anyway |
| Display | SSD1306 OLED 128×64 | I2C: SDA=GPIO41, SCL=GPIO42 |
| Button | Boot button GPIO 0 | INPUT_PULLUP. Short=Yes, Long(>1s)=No |

---

## Network Config

| Item | Value |
|------|-------|
| WiFi SSID | Opportunity MER-1 |
| WiFi Password | spykids1815 |
| Server LAN IP | 192.168.0.135 |
| Server Port | 8001 (8000 has Windows TIME_WAIT lock from old sessions) |
| WebSocket Path | /ws |

---

## Environment Variables (`weatherbot.env`)

| Variable | Status | Value |
|----------|--------|-------|
| LLM_PROVIDER | ✅ Set | openrouter |
| LLM_MODEL | ✅ Set | nvidia/nemotron-3-super-120b-a12b:free |
| OPENROUTER_API_KEY | ✅ Set | sk-or-v1-... |
| OPENWEATHER_API_KEY | ✅ Set | 6e37bbb7... |
| DEFAULT_CITY | ✅ Set | Hyderabad |
| NEWS_API_KEY | ❓ Unknown | Check weatherbot.env |
| HOME_ASSISTANT_URL | ❓ Unknown | Not configured |
| HOME_ASSISTANT_TOKEN | ❓ Unknown | Not configured |
| WHATSAPP credentials | ❓ Unknown | Not configured |
| GOOGLE_SHEET_ID | ❓ Unknown | Not configured |

---

## Server Status

| Module | File | Status |
|--------|------|--------|
| FastAPI app | `server/main.py` | ✅ Rewritten (modular) |
| Config (Pydantic) | `server/config.py` | ✅ Created |
| LLM wrapper | `server/llm.py` | ✅ Created |
| Script runner | `server/script_runner.py` | ✅ Created |
| Session + agentic loop | `server/session.py` | ✅ Created |
| get_weather | `execution/get_weather.py` | ✅ Working |
| get_news | `execution/get_news.py` | ✅ Script ready, untested |
| web_research | `execution/web_research.py` | ✅ Script ready, untested |
| smart_home | `execution/smart_home.py` | ⚠️ Needs HA credentials |
| send_whatsapp | `execution/send_whatsapp.py` | ⚠️ Needs Twilio creds |
| append_to_sheet | `execution/append_to_sheet.py` | ⚠️ Needs Google OAuth |

**Run command:**
```bash
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
```

---

## Firmware Status

| Module | File | Status |
|--------|------|--------|
| WiFi connect | `src/main.cpp` | ✅ Working |
| WebSocket client | `src/main.cpp` | ⚠️ Connects but was flaky — needs retest with new FW |
| OLED display | `src/display.cpp` | ✅ Rewritten — safe init (fails silently if not wired) |
| State machine | `src/main.cpp` | ✅ Added: DISCONNECTED/IDLE/THINKING/CONFIRM/ERROR |
| Button input | `src/main.cpp` | ✅ Short=Yes, Long=No |
| Audio | — | ❌ Removed (ESP8266Audio caused 83% flash + crashes) |

**Flash command:** PlatformIO → Upload (→ arrow in status bar)
**Monitor:** 115200 baud

**Expected serial on successful boot:**
```
=== Deskbot booting ===
[WiFi] Connecting to Opportunity MER-1
[WiFi] Connected — 192.168.0.xxx
[WS] Connecting to 192.168.0.135:8000/ws
[WS] Connected!
```

---

## Phase Tracker

### ✅ Phase 1 — Server + LLM Working
- [x] FastAPI WebSocket server running on port 8000
- [x] OpenRouter LLM (nvidia/nemotron) working
- [x] get_weather skill returning results
- [x] Agentic loop (3-round max)
- [x] Confirmation gate pattern
- [x] test_chat.py for local testing

### ✅ Phase 2 — Firmware Stabilization + Modular Server
- [x] Server restructured into `server/` modules
- [x] AGENTS.md + all 6 directives created
- [x] README.md + BUILD_STATUS.md written
- [x] Firmware flashed — ESP32-S3 XH-S3E on esp32-s3-devkitc-1
- [x] OLED working — SDA=41, SCL=42, USB CDC serial enabled
- [x] WebSocket connected (firewall: Public profile disabled or Private set)
- [x] **Full E2E verified: button → weather → OLED shows result ✅**

### ⏳ Phase 3 — Skills Expansion
- [ ] All 6 skills verified end-to-end
- [ ] data/contacts.json populated
- [ ] data/device_map.json populated (if HA used)
- [ ] Morning briefing skill (parallel: weather + news + calendar)

### ⏳ Phase 4 — Voice Input (Requires ESP32-S3)
- [ ] Switch MCU to ESP32-S3 XH-S3E
- [ ] Groq Whisper API for STT
- [ ] Button-to-record flow (push = start recording, release = transcribe)
- [ ] Edge-TTS or Groq TTS for audio response
- [ ] Binary WebSocket protocol for audio frames

---

## Known Issues & Root Causes

| Issue | Root Cause | Fix Applied |
|-------|-----------|-------------|
| Guru Meditation Error crash loop | ESP8266Audio library → 83% flash, OOM | Removed audio library entirely |
| OLED init crashing device | Adafruit SSD1306 init failing hard | Now fails silently, firmware continues |
| WS constantly disconnecting | OLED/Audio OOM killing WiFi stack | Minimal FW: no OLED, now adding back safely |
| LLM 400 Bad Request (Groq) | Outdated model name `llama3-8b-8192` | Switched to OpenRouter |
| OpenRouter 404 | Wrong model path format | Verified working model |
| weatherbot.env not loading | `load_dotenv()` called without path | Explicit `Path(__file__).parent.parent / "weatherbot.env"` |
| Port 8000 already in use | Previous server not killed | `netstat -ano | findstr :8000` then `taskkill /PID x /F` |

---

## Quick Commands

```bash
# Start server
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000

# Test without ESP32
python test_chat.py

# Kill port 8000 (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Check server health
curl http://192.168.0.135:8000/

# PlatformIO build only (no flash)
pio run

# PlatformIO build + flash
pio run --target upload
```

---

## File Index

```
Deskbot-agent/
├── server/                   ← Modular server (NEW)
│   ├── main.py
│   ├── config.py
│   ├── session.py
│   ├── llm.py
│   └── script_runner.py
├── execution/                ← Tool scripts (unchanged)
│   ├── get_weather.py
│   ├── get_news.py
│   ├── web_research.py
│   ├── smart_home.py
│   ├── send_whatsapp.py
│   └── append_to_sheet.py
├── directives/               ← Skill rules (expanded)
│   ├── get_weather.md
│   ├── get_news.md
│   ├── web_research.md
│   ├── smart_home.md
│   ├── send_whatsapp.md
│   └── append_to_sheet.md
├── data/
│   ├── contacts.json
│   └── device_map.json
├── memory/
├── AGENTS.md                 ← LLM system prompt
├── README.md
├── BUILD_STATUS.md           ← This file
├── weatherbot.env
├── requirements.txt
└── test_chat.py

Deskbot_firmware/src/
├── main.cpp                  ← State machine + button + WiFi + WS
├── display.cpp               ← OLED state renderer
└── display.h
```
