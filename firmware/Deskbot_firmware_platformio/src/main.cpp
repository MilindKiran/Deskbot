#include <Arduino.h>
#include <WiFi.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include "display.h"

// ─── CONFIG ───────────────────────────────────────────────────────────────────
const char* ssid      = "Opportunity MER-1";
const char* password  = "spykids1815";
const char* serverIP  = "192.168.0.135";
#define SERVER_PORT  8001
#define WS_PATH      "/ws"
#define BUTTON_PIN   0

// ─── State ────────────────────────────────────────────────────────────────────
WebSocketsClient wsClient;
BotState   botState     = BotState::DISCONNECTED;
bool       confirmPending = false;
String     confirmId      = "";

// ─── WebSocket event handler ──────────────────────────────────────────────────
void onWebSocketEvent(WStype_t type, uint8_t* payload, size_t length) {
  switch (type) {

    case WStype_DISCONNECTED:
      Serial.println("[WS] Disconnected");
      botState = BotState::DISCONNECTED;
      displayState(botState);
      break;

    case WStype_CONNECTED:
      Serial.println("[WS] Connected!");
      botState = BotState::IDLE;
      displayState(botState);
      break;

    case WStype_TEXT: {
      String msg = String((char*)payload);
      Serial.printf("[WS] %s\n", msg.c_str());

      StaticJsonDocument<1024> doc;
      if (deserializeJson(doc, msg)) return;

      const String msgType = doc["type"] | "";

      // ── state update from server ──────────────────────────────────────────
      if (msgType == "state") {
        const String state = doc["state"] | "";
        if      (state == "thinking") { botState = BotState::THINKING; displayState(botState); }
        else if (state == "idle")     { botState = BotState::IDLE;     displayState(botState); }
        else if (state == "confirm")  { botState = BotState::CONFIRM;  /* displayConfirm called on confirm msg */ }
        else if (state == "error")    { botState = BotState::ERROR;    displayState(botState); }

      // ── display text ──────────────────────────────────────────────────────
      } else if (msgType == "display") {
        String text = doc["text"] | "";
        Serial.printf("[DISPLAY] %s\n", text.c_str());
        displayMessage(text);

      // ── speak (text only for now — log to serial) ─────────────────────────
      } else if (msgType == "speak") {
        Serial.printf("[SPEAK] %s\n", (const char*)doc["text"]);
        // TODO Phase 4: send to TTS / I2S speaker

      // ── confirmation request ──────────────────────────────────────────────
      } else if (msgType == "confirm") {
        confirmId      = doc["id"] | "";
        confirmPending = true;
        botState       = BotState::CONFIRM;
        String confMsg = doc["message"] | "Confirm?";
        displayConfirm(confMsg);
        Serial.printf("[CONFIRM] %s (id: %s)\n", confMsg.c_str(), confirmId.c_str());
      }
      break;
    }

    case WStype_ERROR:
      Serial.printf("[WS] Error: %s\n", payload ? (char*)payload : "null");
      botState = BotState::ERROR;
      displayState(botState);
      break;

    case WStype_PING:
    case WStype_PONG:
      break;

    default: break;
  }
}

// ─── Send helpers ─────────────────────────────────────────────────────────────
void sendInput(const String& text) {
  StaticJsonDocument<256> doc;
  doc["type"] = "input";
  doc["text"] = text;
  String out;
  serializeJson(doc, out);
  wsClient.sendTXT(out);
  Serial.printf("[SEND] input: %s\n", text.c_str());
  botState = BotState::THINKING;
  displayState(botState);
}

void sendConfirmResponse(bool approved) {
  StaticJsonDocument<256> doc;
  doc["type"]     = "confirm_response";
  doc["id"]       = confirmId;
  doc["approved"] = approved;
  String out;
  serializeJson(doc, out);
  wsClient.sendTXT(out);
  Serial.printf("[CONFIRM] %s → %s\n", confirmId.c_str(), approved ? "YES" : "NO");
  confirmPending = false;
  confirmId      = "";
  botState       = BotState::THINKING;
  displayState(botState);
}

// ─── Setup ────────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  // ESP32-S3 USB CDC: wait up to 2s for host to connect, then continue
  unsigned long _t = millis();
  while (!Serial && millis() - _t < 2000) delay(10);
  delay(100);
  Serial.println("\n=== Deskbot booting ===");

  pinMode(BUTTON_PIN, INPUT_PULLUP);

  // Init OLED — fails silently if not connected
  displayInit();
  displayState(BotState::DISCONNECTED);

  // WiFi
  Serial.printf("[WiFi] Connecting to %s\n", ssid);
  WiFi.begin(ssid, password);
  int attempt = 0;
  while (WiFi.status() != WL_CONNECTED && attempt < 30) {
    delay(500);
    Serial.print(".");
    attempt++;
  }
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\n[WiFi] FAILED — check SSID/password");
    displayMessage("WiFi Failed\nCheck SSID\nor password");
    return;
  }
  Serial.printf("\n[WiFi] Connected — IP: %s\n", WiFi.localIP().toString().c_str());
  displayMessage("WiFi OK\n" + WiFi.localIP().toString());
  delay(800);

  // WebSocket
  Serial.printf("[WS] Connecting to %s:%d%s\n", serverIP, SERVER_PORT, WS_PATH);
  wsClient.onEvent(onWebSocketEvent);
  wsClient.begin(serverIP, SERVER_PORT, WS_PATH);
  wsClient.setReconnectInterval(3000);
}

// ─── Loop ─────────────────────────────────────────────────────────────────────
bool          lastBtn    = HIGH;
unsigned long pressStart = 0;

void loop() {
  wsClient.loop();

  bool btn = digitalRead(BUTTON_PIN);

  // Track press start
  if (btn == LOW && lastBtn == HIGH) {
    pressStart = millis();
  }

  // On release
  if (btn == HIGH && lastBtn == LOW) {
    unsigned long held = millis() - pressStart;

    if (confirmPending) {
      // Short press (<1s) = YES, Long press (>=1s) = NO
      sendConfirmResponse(held < 1000);

    } else if (botState == BotState::IDLE) {
      // TODO: Replace hardcoded text with user's actual query
      // Phase 4: record audio → transcribe → sendInput(transcript)
      sendInput("whats the weather in hyderabad");
    }
    // Ignore button press during THINKING state
  }

  lastBtn = btn;
  delay(10);
}
