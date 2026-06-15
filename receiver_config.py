"""
Receiver Configuration and Constants
Defines all pin assignments, preset values, and system constants
"""

# ===== GPIO PIN ASSIGNMENTS =====
# Motor driver control pins
PIN_STOP = 14           # Boolean output, active LOW
PIN_DIRECTION = 13      # Boolean output, active LOW
PIN_BRAKE = 23          # Boolean output, active HIGH
PIN_PWM_LEFT = 16       # ADC/PWM output for left wheel
PIN_PWM_RIGHT = 17      # ADC/PWM output for right wheel

# PWM Configuration
PWM_FREQUENCY = 200     # Frequency in Hz
PWM_MAX_DUTY = 200      # Maximum duty cycle percentage

# ===== SIMPLE THROTTLE MODE PRESETS =====
SIMPLE_FORWARD_THRESHOLD = 30      # Y value threshold for forward motion
SIMPLE_BACKWARD_THRESHOLD = -30    # Y value threshold for backward motion
SIMPLE_FORWARD_DUTY = 8          # PWM duty cycle when moving forward, was 20
SIMPLE_BACKWARD_DUTY = 8          # PWM duty cycle when moving backward, was 15

# Standing turn thresholds
SIMPLE_STANDING_RIGHT_THRESHOLD = 25    # X value for standing right turn
SIMPLE_STANDING_LEFT_THRESHOLD = -25    # X value for standing left turn
SIMPLE_STANDING_TURN_DUTY = 8          # PWM duty cycle for standing turns

# Moving turn thresholds
SIMPLE_MOVING_RIGHT_THRESHOLD = 30      # X value for moving right turn
SIMPLE_MOVING_LEFT_THRESHOLD = -30      # X value for moving left turn

# ===== FULL THROTTLE MODE PRESETS =====
FULL_CALIBRATION_MULTIPLIER = 0.30      # Y value to PWM conversion factor
FULL_BACKWARD_SPEED_FACTOR = 1.0        # Backward speed was half of forward
FULL_FORWARD_THRESHOLD = 14              # Y > 0 means forward
FULL_BACKWARD_THRESHOLD = -20             # Y < 0 means backward

# ===== FAIL-SAFE SETTINGS =====
FAIL_SAFE_TIMEOUT = 3.0                 # Timeout in seconds

# ===== INITIAL STATE =====
INITIAL_STOP_OUTPUT = True             # HIGH = True, LOW = False
INITIAL_DIRECTION_OUTPUT = True        # HIGH = True, LOW = False
INITIAL_BRAKE_OUTPUT = False           # HIGH = False, LOW = True (active HIGH)
INITIAL_THROTTLE_MODE = "Simple"       # "Simple" or "Full"
INITIAL_LEFT_PWM = 0
INITIAL_RIGHT_PWM = 0

# ===== MESSAGE IDENTIFIERS =====
JOYSTICK_MSG_IDENTIFIER = "xCal:"       # String to identify joystick messages

# ===== BUTTON MESSAGES =====
BUTTON_AHEAD_FULL = "Ahead Full"
BUTTON_SIMPLIFY = "Simplify"
BUTTON_STOP_ON = "Stop on"
BUTTON_CONTINUE = "Continue"
BUTTON_BRAKE = "BrakeOn"
BUTTON_BRAKE_OFF = "BrakeOff"

# ===== PRINT MESSAGES =====
PRINT_FULL = "Full"
PRINT_SIMPLE = "Simple"
PRINT_COAST = "Coast"
PRINT_DRIVE = "Drive"
PRINT_BRAKE = "Brake"
PRINT_BRAKE_OFF = "Brake Off"
PRINT_CONNECTION_FAILED = "Connection Failed"

# ===== BATTERY VOLTAGE MONITORING =====
# ADC Pins: GPIO34 (6V ESP32 battery), GPIO35 (36-42V motor battery)
# ADC value range: 0-4095 maps to 0-3.3V
BATTERY_ADC_MAX = 4095
BATTERY_VOLTAGE_MAX = 3.3

# 6V ESP32 battery thresholds (voltage divider scales 7.4V max to 3.3V)
BATTERY_6V_MIN = 2.37              # ADC reading for 6.5V minimum
BATTERY_6V_WARN = 2.59             # ADC reading for 6.9V warning threshold
BATTERY_6V_NOMINAL = 3.3           # ADC reading for 7.4V (fully charged)

# 36V motor battery thresholds (voltage divider scales 42V max to 3.3V)
BATTERY_36V_MIN = 1.76             # ADC reading for 24V minimum
BATTERY_36V_WARN = 1.97           # ADC reading for 26.7V warning threshold
BATTERY_36V_NOMINAL = 3.3          # ADC reading for 42V (fully charged)

# Depletion rate estimate for battery warning
BATTERY_DEPLETION_RATE_MIN = 0.05  # Estimated mV per minute (tunable)
BATTERY_CHECK_INTERVAL = 60        # Read battery every 60 seconds
