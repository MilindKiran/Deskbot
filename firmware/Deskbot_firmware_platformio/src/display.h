#pragma once
#include <Arduino.h>
#include <Adafruit_SSD1306.h>

// Bot states — must match server-side state names
enum class BotState {
    DISCONNECTED,   // Not connected to server
    IDLE,           // Connected, ready for input
    THINKING,       // LLM is processing
    CONFIRM,        // Waiting for user to approve/reject
    ERROR           // Something went wrong
};

// Call once in setup(), after Serial.begin()
// Safe: fails silently if OLED is not wired
void displayInit();

// Render a full-screen state indicator
void displayState(BotState s);

// Render up to 3 lines of text (for display_text from server)
// Splits on \n automatically
void displayMessage(const String& text);

// Render confirmation screen with message
void displayConfirm(const String& msg);
