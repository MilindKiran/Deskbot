#include "display.h"
#include <Wire.h>
#include <Adafruit_GFX.h>

#define SCREEN_W  128
#define SCREEN_H   64
#define OLED_ADDR 0x3C
#define SDA_PIN    41
#define SCL_PIN    42

static Adafruit_SSD1306 oled(SCREEN_W, SCREEN_H, &Wire, -1);
static bool _ok = false;

// ── Internals ─────────────────────────────────────────────────────────────────

static void _cls() {
    if (!_ok) return;
    oled.clearDisplay();
}

static void _flush() {
    if (!_ok) return;
    oled.display();
}

static void _text(int x, int y, const String& s, uint8_t size = 1) {
    oled.setTextSize(size);
    oled.setTextColor(SSD1306_WHITE);
    oled.setCursor(x, y);
    oled.print(s);
}

static void _header(const String& title) {
    _text(0, 0, title, 1);
    oled.drawFastHLine(0, 11, SCREEN_W, SSD1306_WHITE);
}

// ── Public API ────────────────────────────────────────────────────────────────

void displayInit() {
    Wire.begin(SDA_PIN, SCL_PIN);
    if (!oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
        // OLED not found or wiring issue — continue without it
        _ok = false;
        Serial.println("[OLED] Not found — continuing without display");
        return;
    }
    _ok = true;
    oled.clearDisplay();
    oled.display();
    Serial.println("[OLED] Initialized");
}

void displayState(BotState s) {
    if (!_ok) return;
    _cls();

    switch (s) {
        case BotState::DISCONNECTED:
            _text(22, 5, "D E S K B O T", 1);
            oled.drawFastHLine(0, 16, SCREEN_W, SSD1306_WHITE);
            _text(10, 28, "Connecting...", 1);
            // Animated waiting dots
            oled.drawCircle(48, 52, 4, SSD1306_WHITE);
            oled.drawCircle(64, 52, 4, SSD1306_WHITE);
            oled.drawCircle(80, 52, 4, SSD1306_WHITE);
            break;

        case BotState::IDLE:
            _text(22, 2, "D E S K B O T", 1);
            oled.drawFastHLine(0, 13, SCREEN_W, SSD1306_WHITE);
            _text(28, 26, "Ready  :)", 1);
            oled.drawFastHLine(0, 50, SCREEN_W, SSD1306_WHITE);
            _text(4, 55, "Press button to ask", 1);
            break;

        case BotState::THINKING:
            _text(22, 2, "D E S K B O T", 1);
            oled.drawFastHLine(0, 13, SCREEN_W, SSD1306_WHITE);
            _text(22, 28, "Thinking...", 1);
            // Spinner: 4 filled dots
            for (int i = 0; i < 4; i++) {
                oled.fillCircle(40 + i * 16, 52, 4, SSD1306_WHITE);
            }
            break;

        case BotState::CONFIRM:
            _header("  CONFIRM?");
            _text(0, 53, "Short=YES    Long=NO", 1);
            oled.drawFastHLine(0, 51, SCREEN_W, SSD1306_WHITE);
            break;

        case BotState::ERROR:
            _text(35, 2, "ERROR", 2);
            oled.drawFastHLine(0, 22, SCREEN_W, SSD1306_WHITE);
            _text(20, 35, "Try again", 1);
            break;
    }

    _flush();
}

void displayMessage(const String& text) {
    if (!_ok) return;
    _cls();

    // Split on \n — up to 3 lines
    String lines[3];
    int    count = 0;
    int    start = 0;

    for (int i = 0; i <= (int)text.length() && count < 3; i++) {
        if (i == (int)text.length() || text[i] == '\n') {
            if (i > start) {
                lines[count++] = text.substring(start, i);
            }
            start = i + 1;
        }
    }

    // Vertical positions for 1, 2, or 3 lines
    static const int yPos[3][3] = {
        {24, 0,  0},   // 1 line
        {15, 36, 0},   // 2 lines
        {5,  25, 45},  // 3 lines
    };

    int set = (count == 1) ? 0 : (count == 2) ? 1 : 2;
    for (int i = 0; i < count; i++) {
        _text(0, yPos[set][i], lines[i], 1);
    }

    _flush();
}

void displayConfirm(const String& msg) {
    if (!_ok) return;
    _cls();

    _header("  CONFIRM?");

    // Word-wrap message across lines 14-49
    String m = msg;
    int y = 15;
    while (m.length() > 0 && y < 50) {
        String chunk = m.substring(0, 21);  // 21 chars per line
        m = (m.length() > 21) ? m.substring(21) : "";
        _text(0, y, chunk, 1);
        y += 11;
    }

    oled.drawFastHLine(0, 51, SCREEN_W, SSD1306_WHITE);
    _text(0, 54, "Short=YES    Long=NO", 1);

    _flush();
}
