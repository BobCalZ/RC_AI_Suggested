"""
Sender Unit for RC Mower - ESP32 MicroPython
Controls the "F" receiver via ESP-NOW with buttons and joystick (3plcs)
Receives status messages from Receiver and displays on LCD1602
"""

import network
import espnow
import machine
import time
import math
import ujson
from machine import ADC, Pin
from lcd1602 import LCD1602

# ===== Configuration =====
BUTTON_PINS = {
    'system_mode': 18,      # System Mode button
    'direction': 17,        # Direction button (deprecated)
    'stop': 22,            # Stop button
    'brake': 5,           # Brake button
}

JOYSTICK_PINS = {
    'x': 32,               # Horizontal axis (ADC pin)
    'y': 33,               # Vertical axis (ADC pin)
}

# Joystick calibration and mapping
JOYSTICK_X_CENTER = 2047
JOYSTICK_Y_CENTER = 2047
JOYSTICK_RANGE = 2047

JOYSTICK_DEADZONE = 14    # sqrt(x^2 + y^2) < 14 for zero

# Message send interval (milliseconds)
MESSAGE_SEND_INTERVAL = 20

# ===== Global State =====
throttle_state = 'simple'  # 'simple' or 'full'
dir_output_state = 'Forward'
stop_output_state = 'Drive'
brake_output_state = 'Brake Off'

previous_button_states = {}
last_joystick_message_time = 0

# LCD and message display state
lcd = None
received_messages = []
current_message_index = 0
display_enabled = True
last_scroll_time = 0
SCROLL_INTERVAL = 0.1

# Page view system
PAGE_VIEW_HOLD_TIME = 2.0
PAGE_NAV_DEBOUNCE = 0.5
TOTAL_PAGES = 4

page_view_mode = False
current_page = 1          # 1=Battery (default), 2=Link, 3=Motor, 4=System
stop_press_start_time = None
long_press_handled = False
last_page_nav_time = 0
last_status = {}           # Latest raw status dict from Receiver
message_count = 0          # Total status messages received

# ===== Hardware Initialization =====
def init_pins():
    """Initialize all pins"""
    buttons = {}
    for name, pin in BUTTON_PINS.items():
        buttons[name] = Pin(pin, Pin.IN, Pin.PULL_UP)
        previous_button_states[name] = 1  # Pulled high when not pressed
    
    joystick = {}
    joystick['x'] = ADC(Pin(JOYSTICK_PINS['x']))
    joystick['y'] = ADC(Pin(JOYSTICK_PINS['y']))
    
    # Set ADC attenuation to 11dB (0-4095 range)
    joystick['x'].atten(ADC.ATTN_11DB)
    joystick['y'].atten(ADC.ATTN_11DB)
    
    return buttons, joystick

# ===== WiFi and ESP-NOW Setup =====
def init_espnow(receiver_mac=b'8\x18+0W\xe0'):
    """
    Initialize WiFi station and ESP-NOW
    receiver_mac: MAC address of receiver (bytes, 6 elements)
    """
    # Initialize WiFi in station mode
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    # Initialize ESP-NOW
    esp_now = espnow.ESPNow()
    esp_now.active(True)
    
    # Add receiver peer if MAC is provided
    if receiver_mac:
        esp_now.add_peer(receiver_mac)
        print(f"Receiver added with MAC: {receiver_mac.hex()}")
    
    # Set up receive callback
    esp_now.irq(lambda x: handle_receive(x))
    
    return esp_now

# ===== Joystick Processing =====
def read_joystick_raw(joystick):
    """Read raw joystick values"""
    x_raw = joystick['x'].read()
    y_raw = joystick['y'].read()
    return x_raw, y_raw

def map_joystick_values(x_raw, y_raw):
    """
    Map raw joystick values (0-4095) to -100 to 100 range
    """
    # Center and normalize
    x_centered = x_raw - JOYSTICK_X_CENTER
    y_centered = y_raw - JOYSTICK_Y_CENTER
    
    # Map to -100 to 100
    x_mapped = int((x_centered / JOYSTICK_RANGE) * 100)
    y_mapped = int((y_centered / JOYSTICK_RANGE) * 100)
    
    # Clamp to [-100, 100]
    x_mapped = max(-100, min(100, x_mapped))
    y_mapped = max(-100, min(100, y_mapped))
    
    return x_mapped, y_mapped

def apply_deadzone(x_mapped, y_mapped):
    """
    Apply deadzone: if sqrt(x^2 + y^2) < 14, set to (0, 0)
    """
    magnitude = math.sqrt(x_mapped**2 + y_mapped**2)
    if magnitude < JOYSTICK_DEADZONE:
        return 0, 0
    return x_mapped, y_mapped

def process_joystick(joystick):
    """Process joystick and return formatted message"""
    x_raw, y_raw = read_joystick_raw(joystick)
    x_mapped, y_mapped = map_joystick_values(x_raw, y_raw)
    x_final, y_final = apply_deadzone(x_mapped, y_mapped)
#    x_final = 0 # for testing only
#    y_final = 80 # for testing only
    # Format message: "hCal: ,{hCal:4}, vCal: ,{vCal:4}"
    message = f"xCal: ,{x_final:4}, yCal: ,{y_final:4}"
    return message, x_final, y_final

# ===== Button Processing =====
def handle_system_mode_button(pressed):
    """Handle System Mode button press/release"""
    global throttle_state
    
    if pressed:
        if throttle_state == 'simple':
            print('full')
            return 'Ahead Full'
        else:
            print('simple')
            return 'Simplify'
    return None

def handle_direction_button(pressed):
    """Handle Direction button press/release (deprecated)"""
    global dir_output_state
    
    if pressed:
        dir_output_state = 'Reverse'
        print('Reverse')
        return 'Reverse'
    else:
        dir_output_state = 'Forward'
        print('Forward')
        return 'Forward'

def handle_stop_button(pressed):
    """Handle Stop button press/release"""
    global stop_output_state
    
    if pressed:
        stop_output_state = 'Coast'
        print('Coast')
        return 'Stop on'
    else:
        stop_output_state = 'Drive'
        print('Drive')
        return 'Continue'

def handle_brake_button(pressed):
    """Handle Brake button press/release"""
    global brake_output_state
    
    if pressed:
        brake_output_state = 'Brake On'
        print('Brake')
        return 'BrakeOn'
    else:
        brake_output_state = 'Brake Off'
        print('Brake Off')
        return 'BrakeOff'

def process_buttons(buttons):
    """Process button state changes and return messages"""
    messages = []
    
    button_handlers = {
        'system_mode': handle_system_mode_button,
        'direction': handle_direction_button,
        'stop': handle_stop_button,
        'brake': handle_brake_button,
    }
    
    for button_name, button_pin in buttons.items():
        current_state = button_pin.value()
        previous_state = previous_button_states[button_name]
        
        # Detect state change (buttons are active low, 0 = pressed)
        if current_state != previous_state:
            pressed = (current_state == 0)
            
            handler = button_handlers[button_name]
            message = handler(pressed)
            
            if message:
                messages.append(message)
            
            previous_button_states[button_name] = current_state
    
    return messages

# ===== Message Reception and Display =====
def handle_receive(esp_now_obj):
    """Handle received messages from Receiver."""
    global throttle_state, last_joystick_message_time, lcd
    global page_view_mode, current_page, stop_press_start_time, long_press_handled, last_page_nav_time, last_status, message_count
    
    try:
        while True:
            try:
                mac, msg = esp_now_obj.irecv(0)  # Non-blocking
                if mac is None:
                    break
                
                # Decode and parse message
                if isinstance(msg, (bytes, bytearray)):
                    msg_str = msg.decode('utf-8')
                else:
                    msg_str = msg
                
                # Try to parse as JSON
                try:
                    status = ujson.loads(msg_str)
                    import time
                    current_time = time.time()
                    
                    # Store raw status for page display
                    global last_status, message_count, current_page, page_view_mode
                    last_status = status
                    message_count += 1
                    
                    # Store in history (keep last 10)
                    scroll_msg, timestamp_line = format_status_message(status, current_time)
                    received_messages.append((scroll_msg, timestamp_line, 0))
                    if len(received_messages) > 10:
                        received_messages.pop(0)
                    current_message_index = len(received_messages) - 1
                    
                    # Update LCD page display (not in page view - user is navigating)
#                    if not page_view_mode:
                    update_lcd_page(current_page, status, current_time)
                    
                    print("Rcvd #{}: {}".format(message_count, scroll_msg.strip()))
                except Exception as pe:
                    print("Failed to parse: {}".format(msg_str))
            except OSError:
                break
    except Exception as e:
        print(f"Receive error: {e}")

def format_status_message(status, current_time=None):
    """
    Format status dictionary into scrolling message and timestamp line.
    
    Args:
        status: Dict with throttle_mode, left_pwm, right_pwm, timestamps, etc.
        current_time: Current time in seconds (for elapsed time calculation)
    
    Returns:
        Tuple of (scroll_message, timestamp_line)
    """
    try:
        if current_time is None:
            import time
            current_time = time.time()
        
        # Extract values for main message
        throttle = status.get('throttle', 'Unknown')[:1].upper()  # S or F
        left_pwm = status.get('L_pwm', 0)
        right_pwm = status.get('R_pwm', 0)
        direction = status.get('dir', 'F')  # F or B
        fail_safe = "FS" if status.get('fail') else "OK"
        
        # Create scrolling message with padding for smooth scroll
        scroll_msg = f"  T:{throttle} L:{left_pwm:>3} R:{right_pwm:>3} D:{direction} {fail_safe}  "
        
        # Calculate elapsed seconds for timestamps
        msg_time = status.get('msg_T', current_time)
        joystick_time = status.get('joystick_T', current_time)
        
        elapsed_msg = max(0, int(current_time - msg_time))
        elapsed_js = max(0, int(current_time - joystick_time))
        
        # Format timestamp line (max 3 digits each, ~16 chars total)
        timestamp_line = f"MT:{elapsed_msg:>3} JT:{elapsed_js:>3}"
        
        return (scroll_msg, timestamp_line)
    except Exception as e:
        print(f"Format error: {e}")
        return ("ERROR", "")

def update_lcd_display_with_scroll(text, timestamp_line, scroll_pos):
    """
    Update LCD with scrolling text on line 1 and timestamp on line 2.
    
    Args:
        text: Message text to scroll
        timestamp_line: Timestamp display string for line 2
        scroll_pos: Current scroll position (0-len(text)-16)
    
    Returns:
        Next scroll position (wraps around)
    """
    global lcd, display_enabled
    
    if not lcd or not display_enabled:
        return 0
    
    try:
        # Extract 16 characters at scroll position for line 1
        max_scroll = len(text) - 16
        if max_scroll <= 0:
            display_text = text[:16]
            if len(display_text) < 16:
                display_text = display_text + (" " * (16 - len(display_text)))
            next_pos = 0
        else:
            display_text = text[scroll_pos:scroll_pos + 16]
            next_pos = (scroll_pos + 1) % (max_scroll + 1)
        
        lcd.display_line(0, display_text)
        lcd.display_line(1, timestamp_line)  # Show timestamps on line 2
        return next_pos
    except Exception as e:
        print(f"LCD scroll error: {e}")
        return 0

def update_lcd_display_scroll():
    """Update LCD with current scrolling message and timestamps."""
    global lcd, received_messages, current_message_index, display_enabled
    
    if not lcd or not display_enabled or not received_messages:
        return
    
    try:
        scroll_msg, timestamp_line, scroll_pos = received_messages[current_message_index]
        # Update scroll position for next call
        new_pos = update_lcd_display_with_scroll(scroll_msg, timestamp_line, scroll_pos)
        received_messages[current_message_index] = (scroll_msg, timestamp_line, new_pos)
    except Exception as e:
        print(f"LCD update error: {e}")
        
# ===== 4-Page LCD Dashboard =====
def format_page_battery(status):
    """Page 1: Battery voltages and warning status."""
    v6 = status.get('b6v', 0.0)
    v36 = status.get('b42v', 0.0)
    crit_6v = status.get('crit6', False)
    warn_6v = status.get('bwn6', False)
    crit_36v = status.get('crit4', False)
    warn_36v = status.get('bwn4', False)
    s6 = "CRIT" if crit_6v else ("WARN" if warn_6v else "OK  ")
    s36 = "CRIT" if crit_36v else ("WARN" if warn_36v else "OK  ")
    line1 = ("6V:{:.2f} 36:{:.2f}".format(v6, v36) + "                ")[:16]
    line2 = ("6V:{} 36:{}".format(s6, s36) + "                ")[:16]
    return line1, line2

def format_page_link(status, current_time):
    """Page 2: Link health — throttle, direction, fail-safe, timestamps."""
    throttle = status.get('throttle', '?')[:1].upper()
    direction = status.get('dir', '?')
    fail_safe = "FS" if status.get('fail') else "OK"
    msg_time = status.get('msgT', current_time)
    js_time = status.get('joyT', current_time)
    elapsed_msg = max(0, int(current_time - msg_time))
    elapsed_js = max(0, int(current_time - js_time))
    line1 = ("T:{} D:{} FS:{}".format(throttle, direction, fail_safe) + "                ")[:16]
    line2 = ("MT:{:>3}s JT:{:>3}s".format(elapsed_msg, elapsed_js) + "                ")[:16]
    return line1, line2

def format_page_motor(status):
    """Page 3: Motor PWM values and direction."""
    left_pwm = status.get('L_pwm', 0)
    right_pwm = status.get('R_pwm', 0)
    direction = status.get('dir', '?')
    throttle = status.get('throttle', '?')[:1].upper()
    line1 = ("L:{:>3} R:{:>3} D:{}".format(left_pwm, right_pwm, direction) + "                ")[:16]
    line2 = ("Mode:{}".format(throttle) + "                ")[:16]
    return line1, line2

def format_page_system(status):
    """Page 4: System health — message count, fail-safe status."""
    global message_count
    fail_safe = "YES" if status.get('fail') else "NO"
    line1 = ("Msgs:{:>5}".format(message_count) + "                ")[:16]
    line2 = ("FailSafe:{}".format(fail_safe) + "                ")[:16]
    return line1, line2

def update_lcd_page(page, status, current_time):
    """Display the specified page on LCD."""
    global lcd
    if not lcd:
        return
    try:
        if not status:
            lcd.display_line(0, "Pg{} No Data     ".format(page)[:16])
            lcd.display_line(1, "Waiting for Rcvr")
            return
        if page == 1:
            line1, line2 = format_page_battery(status)
        elif page == 2:
            line1, line2 = format_page_link(status, current_time)
        elif page == 3:
            line1, line2 = format_page_motor(status)
        else:
            line1, line2 = format_page_system(status)
        lcd.display_line(0, line1)
        lcd.display_line(1, line2)
    except Exception as e:
        print("LCD page error: {}".format(e))

# ===== Main Control Loop =====
def main(receiver_mac=b'8\x18+0W\xe0'):
    """
    Main control loop for Sender Unit
    receiver_mac: MAC address of receiver (tuple or bytes of 6 elements)
    """
    global throttle_state, last_joystick_message_time, lcd
    global page_view_mode, current_page, stop_press_start_time, long_press_handled, last_page_nav_time, last_status, message_count
    # Initialize hardware
    print("Initializing pins...")
    buttons, joystick = init_pins()
    
    # Initialize LCD
    print("Initializing LCD...")
    try:
        lcd = LCD1602(i2c_addr=0x27, sda_pin=21, scl_pin=23)
        lcd.clear()
        lcd.display_line(0, "Sender Ready")
        lcd.display_line(1, "Waiting...")
        print("LCD initialized")
    except Exception as e:
        print(f"LCD init error: {e}")
        lcd = None
    
    # Initialize ESP-NOW
    print("Initializing ESP-NOW...")
    if receiver_mac is None:
        # Default receiver MAC (change to your receiver's actual MAC)
        receiver_mac = b'\xff\xff\xff\xff\xff\xff'  # Broadcast
    elif isinstance(receiver_mac, (list, tuple)):
        receiver_mac = bytes(receiver_mac)
    
    esp_now = init_espnow(receiver_mac)
    
    print("Sender Unit started. Waiting for commands...")
    
    last_time = time.time()
    last_scroll_time = time.time()
    
    try:
        while True:
            current_time = time.time()
            dt = current_time - last_time
            
            # Long-press detection on Stop button (2 sec = toggle page view)
            stop_pin_state = buttons['stop'].value()
            if stop_pin_state == 0:  # Pressed (active low)
                if stop_press_start_time is None:
                    stop_press_start_time = current_time
                elif not long_press_handled and (current_time - stop_press_start_time) >= PAGE_VIEW_HOLD_TIME:
                    page_view_mode = not page_view_mode
                    long_press_handled = True
                    print("Page view: {} page {}".format("ON" if page_view_mode else "OFF", current_page))
                    if page_view_mode:
                        esp_now.send(receiver_mac, 'Stop on')
                    update_lcd_page(current_page, last_status, current_time)
            else:  # Released
                stop_press_start_time = None
                long_press_handled = False

            # Process buttons
            button_messages = process_buttons(buttons)
            for msg in button_messages:
                # Suppress Stop/Continue for long-press (already handled above)
                if msg in ('Stop on', 'Continue') and long_press_handled:
                    continue
                print("Button: {}".format(msg))
                esp_now.send(receiver_mac, msg)
                if msg == 'Ahead Full':
                    throttle_state = 'full'
                elif msg == 'Simplify':
                    throttle_state = 'simple'

            # Process joystick at regular intervals
            if (current_time - last_joystick_message_time) >= (MESSAGE_SEND_INTERVAL / 1000.0):
                joystick_message, x_val, y_val = process_joystick(joystick)
                if page_view_mode:
                    # Navigate pages — joystick Y > 50 = next, < -50 = previous
                    if y_val > 50 and (current_time - last_page_nav_time) >= PAGE_NAV_DEBOUNCE:
                        current_page = (current_page % TOTAL_PAGES) + 1
                        update_lcd_page(current_page, last_status, current_time)
                        last_page_nav_time = current_time
                        print("Page: {}".format(current_page))
                    elif y_val < -50 and (current_time - last_page_nav_time) >= PAGE_NAV_DEBOUNCE:
                        current_page = ((current_page - 2) % TOTAL_PAGES) + 1
                        update_lcd_page(current_page, last_status, current_time)
                        last_page_nav_time = current_time
                        print("Page: {}".format(current_page))
                else:
                    esp_now.send(receiver_mac, ujson.dumps(joystick_message))
                    print(joystick_message)
                last_joystick_message_time = current_time            
            # Small delay to prevent CPU hogging
            time.sleep(0.01)
            
    except KeyboardInterrupt:
        print("Shutting down...")
        esp_now.active(False)

# ===== Testing Mode =====
def test_buttons():
    """Test button functionality without ESP-NOW"""
    print("Testing buttons...")
    buttons, _ = init_pins()
    
    while True:
        button_messages = process_buttons(buttons)
        for msg in button_messages:
            print(f"Message: {msg}")
        time.sleep(0.01)

def test_joystick():
    """Test joystick functionality"""
    print("Testing joystick...")
    _, joystick = init_pins()
    
    while True:
        message, x, y = process_joystick(joystick)
        print(message)
        time.sleep(0.05)

if __name__ == '__main__':
    # IMPORTANT: Set the receiver's MAC address here
    # Example: receiver_mac = b'\x24\x0a\x0b\x0c\x0d\x0e'
    # or use broadcast: b'\xff\xff\xff\xff\xff\xff'
    
    main(receiver_mac=b'8\x18+0W\xe0')
    # Uncomment below to test individual components:
    # test_buttons()
    # test_joystick()

# Make functions available in REPL after program stops
print("Type 'print_message_history()' to view the last 10 status messages")
