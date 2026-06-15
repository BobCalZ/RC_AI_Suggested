# Bidirectional Communication Setup

## Overview
The Receiver and Sender now support two-way ESP-NOW communication with an LCD1602 display on the Sender to show status updates from the Receiver.

## What Was Changed

### 1. New Files Created
- **`lcd1602.py`** — LCD1602 I2C driver for 0x3F address
  - Handles 4-bit mode initialization
  - Provides display methods for 2-line 16-character display
  - I2C pins: SDA=GPIO21, SCL=GPIO23

### 2. Receiver (`main.py`) Updates
- **Added `_send_status_to_sender()` method:**
  - Collects current status: throttle_mode, left_pwm, right_pwm, msg_time, fail_safe, direction, calibration, joystick_time
  - Sends as JSON via `send_to_peer()`
  
- **Stop Button Handler Updated:**
  - When "Stop on" button pressed, Receiver collects all status info and sends to Sender

### 3. Sender (`sender_unitv2G.py`) Updates
- **Added LCD initialization** in main():
  - I2C address 0x3F on GPIO21/23
  - Displays "Sender Ready" on startup

- **Added receive handler** `handle_receive()`:
  - Receives status JSON from Receiver
  - Parses and formats messages
  - Stores last 10 messages in memory
  - Updates LCD display

- **Message format function** `format_status_message()`:
  - Abbreviates status to fit 16-char LCD
  - Line 1: "T:S L:100 R: 50" (throttle mode, left PWM, right PWM)
  - Line 2: "D:H OK" (direction high/low, fail-safe status)

- **Stop Button Display Control:**
  - Press Stop button to toggle LCD display on/off
  - Display shows last received status message
  - When off, LCD is cleared

## Message Flow

```
1. Sender sends "Stop on" button message to Receiver
   ↓
2. Receiver receives button message in _on_message_received()
   ↓
3. Receiver's _handle_button_message() detects "Stop on"
   ↓
4. Receiver calls _send_status_to_sender() 
   ↓
5. Receiver sends JSON status via send_to_peer() to Sender MAC b'8\x18+0\x8a\xf0'
   ↓
6. Sender receives message in handle_receive() callback
   ↓
7. Sender formats and stores message
   ↓
8. Sender updates LCD with formatted status
```

## Files Modified
1. `/Users/ctlrbob_1/Documents/ESP32MicroPython/VS Code Projects/RC_AI_Suggested/main.py`
   - Added `_send_status_to_sender()` method
   - Modified Stop button handler

2. `/Users/ctlrbob_1/Documents/ESP32MicroPython/VS Code Projects/RC_AI_Suggested/sender_unitv2G.py`
   - Added LCD import and initialization
   - Added `handle_receive()` callback
   - Added `format_status_message()` formatter
   - Added `update_lcd_display()` display update
   - Updated `init_espnow()` to set receive callback
   - Updated main loop for Stop button LCD control
   - Added LCD global state tracking

3. `/Users/ctlrbob_1/Documents/ESP32MicroPython/VS Code Projects/RC_AI_Suggested/lcd1602.py`
   - **NEW** — Complete LCD1602 driver module

## Testing Steps

1. **Upload files to ESP32 devices:**
   - `main.py` to Receiver
   - `sender_unitv2G.py` and `lcd1602.py` to Sender

2. **Verify initialization:**
   - Sender console should show "LCD initialized"
   - Sender LCD should display "Sender Ready"

3. **Test bidirectional communication:**
   - Press Stop button on Sender
   - Sender should send "Stop on" message to Receiver
   - Receiver should send status back to Sender
   - Sender LCD should display status like "T:S L:100 R: 50" on line 1

4. **Verify LCD display:**
   - Check that throttle mode, PWM values, and status appear correctly
   - Press Stop button again to toggle display off (LCD clears)
   - Press again to toggle back on (shows last message)

## Status Message Format

JSON sent from Receiver to Sender:
```json
{
  "throttle_mode": "Simple",
  "left_pwm": 100,
  "right_pwm": 50,
  "msg_time": 1234567.89,
  "fail_safe": false,
  "direction": "HIGH",
  "calibration": 2.0,
  "joystick_time": 1234567.85
}
```

LCD display format:
- Line 1: "T:S L:100 R: 50" (throttle, left PWM, right PWM)
- Line 2: "D:H OK" (direction, fail-safe status)

## LCD Display States

- **Startup:** "Sender Ready" / "Waiting..."
- **Message received:** Shows formatted status (toggled by Stop button)
- **Display off:** Blank LCD

## Notes

- Messages are stored with last 10 kept in memory
- Display toggles on/off with Stop button press
- If LCD initialization fails, sender still operates normally (just without display)
- JSON parsing handles status field variations gracefully
