/*
 * Deskbot Firmware — ESP32 WebSocket AI Desk Companion
 *
 * Hardware:
 *   - ESP32-WROOM-32
 *   - OLED SSD1306 128x64 (I2C: SDA=21, SCL=22)
 *   - MAX98357A I2S DAC (BCLK=26, LRC=25, DIN=27)
 *   - Push Button (GPIO 0 / BOOT button)
 *
 * Edit the 3 config lines below before flashing.
 */

#include <WiFi.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "AudioFileSourceHTTPStream.h"
#include "AudioGeneratorMP3.h"
#include "AudioOutputI2S.h"

// ─── EDIT THESE 3 LINES BEFORE UPLOADING ─────────────────────────────────────
const char* ssid       = "Opportunity MER-1";   // Your WiFi SSID
const char* password   = "spykids1815";       // Your WiFi password
const char* serverIP   = "192.168.0.135";   // Your PC's local IP (run ipconfig)
// ─────────────────────────────────────────────────────────────────────────────

#define SERVER_PORT       8000
#define WS_PATH           "/ws"

// OLED display
#define SCREEN_WIDTH      128
#define SCREEN_HEIGHT     64
#define OLED_RESET        -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// I2S audio pins
#define I2S_BCLK          26
#define I2S_LRC           25
#define I2S_DOUT          27

// Button
#define BUTTON_PIN        0   // GPIO 0 = BOOT button (active LOW)

// WebSocket client
WebSocketsClient wsClient;

// Audio
AudioGeneratorMP3*      mp3       = nullptr;
AudioFileSourceHTTPStream* source = nullptr;
AudioOutputI2S*         out       = nullptr;

// State
bool  confirmPending    = false;
String confirmId        = "";
unsigned long lastRetry = 0;

// ─── Display helpers ──────────────────────────────────────────────────────────

void showText(const String& line1, const String& line2 = "", const String& line3 = "") {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);  display.println(line1);
  display.setCursor(0, 22); display.println(line2);
  display.setCursor(0, 44); display.println(line3);
  display.display();
}

void blinkDisplay() {
  display.invertDisplay(true);  delay(150);
  display.invertDisplay(false); delay(150);
  display.invertDisplay(true);  delay(150);
  display.invertDisplay(false);
}

// ─── Audio ───────────────────────────────────────────────────────────────────

void playAudioFromURL(const String& url) {
  if (mp3 && mp3->isRunning()) { mp3->stop(); }
  delete mp3;  delete source;  delete out;

  out    = new AudioOutputI2S();
  out->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
  out->SetGain(0.8);

  source = new AudioFileSourceHTTPStream(url.c_str());
  mp3    = new AudioGeneratorMP3();
  mp3->begin(source, out);
}

void loopAudio() {
  if (mp3 && mp3->isRunning()) {
    if (!mp3->loop()) { mp3->stop(); }
  }
}

// ─── WebSocket event handler ─────────────────────────────────────────────────

void onWebSocketEvent(WStype_t type, uint8_t* payload, size_t length) {
  switch (type) {
    case WStype_DISCONNECTED:
      showText("Disconnected", "Reconnecting...");
      break;

    case WStype_CONNECTED:
      showText("Connected!", "Ready");
      blinkDisplay();
      break;

    case WStype_TEXT: {
      String msg = String((char*)payload);
      StaticJsonDocument<1024> doc;
      DeserializationError err = deserializeJson(doc, msg);
      if (err) { Serial.println("JSON parse error"); return; }

      String msgType = doc["type"] | "";

      if (msgType == "display") {
        String text = doc["text"] | "";
        // Split text into 3 display lines (21 chars each)
        showText(
          text.substring(0, 21),
          text.length() > 21 ? text.substring(21, 42) : "",
          text.length() > 42 ? text.substring(42, 63) : ""
        );
      }
      else if (msgType == "speak") {
        String audioUrl = doc["audio_url"] | "";
        if (audioUrl.length() > 0) { playAudioFromURL(audioUrl); }
      }
      else if (msgType == "confirm") {
        String message  = doc["message"] | "Confirm?";
        confirmId       = doc["id"] | "";
        confirmPending  = true;
        showText("Confirm?", message.substring(0, 21), "Press=Yes  Hold=No");
      }
      else if (msgType == "status") {
        showText(doc["text"] | "...");
      }
      break;
    }

    case WStype_ERROR:
      showText("WebSocket Error");
      break;

    default: break;
  }
}

// ─── Send helpers ─────────────────────────────────────────────────────────────

void sendInput(const String& text) {
  StaticJsonDocument<256> doc;
  doc["type"] = "input";
  doc["text"] = text;
  String out_str;
  serializeJson(doc, out_str);
  wsClient.sendTXT(out_str);
}

void sendConfirmResponse(bool approved) {
  StaticJsonDocument<256> doc;
  doc["type"]     = "confirm_response";
  doc["id"]       = confirmId;
  doc["approved"] = approved;
  String out_str;
  serializeJson(doc, out_str);
  wsClient.sendTXT(out_str);
  confirmPending = false;
  confirmId      = "";
}

// ─── Setup ───────────────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);

  // Init OLED
  Wire.begin(21, 22);
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED init failed");
    while (true) delay(100);
  }
  display.clearDisplay();
  display.display();

  // Connect WiFi
  showText("Connecting WiFi...", ssid);
  WiFi.begin(ssid, password);
  int attempt = 0;
  while (WiFi.status() != WL_CONNECTED && attempt < 30) {
    delay(500);
    attempt++;
  }
  if (WiFi.status() != WL_CONNECTED) {
    showText("WiFi Failed!", "Check credentials");
    while (true) delay(1000);
  }
  showText("WiFi OK", WiFi.localIP().toString());
  delay(1000);

  // Connect WebSocket
  showText("Connecting to", "server...", serverIP);
  wsClient.begin(serverIP, SERVER_PORT, WS_PATH);
  wsClient.onEvent(onWebSocketEvent);
  wsClient.setReconnectInterval(5000);
}

// ─── Main loop ───────────────────────────────────────────────────────────────

bool lastButtonState   = HIGH;
unsigned long pressStart = 0;

void loop() {
  wsClient.loop();
  loopAudio();

  bool buttonState = digitalRead(BUTTON_PIN);

  if (buttonState == LOW && lastButtonState == HIGH) {
    // Button just pressed
    pressStart = millis();
  }

  if (buttonState == HIGH && lastButtonState == LOW) {
    unsigned long held = millis() - pressStart;

    if (confirmPending) {
      // Short press = confirm yes, long press (>1s) = confirm no
      sendConfirmResponse(held < 1000);
      showText(held < 1000 ? "Confirmed!" : "Cancelled");
    } else {
      // Regular press = trigger request
      sendInput("button_pressed");
      showText("Thinking...");
    }
  }

  lastButtonState = buttonState;
  delay(10);
}
