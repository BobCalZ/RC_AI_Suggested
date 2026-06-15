"""
State Management
Tracks receiver state including throttle mode, stop state, brake state, and timing
"""

import time
import receiver_config as config


class ReceiverState:
    """Manages all receiver internal state."""
    
    def __init__(self):
        """Initialize receiver state to defaults."""
        # Throttle mode state
        self.throttle_mode = config.INITIAL_THROTTLE_MODE  # "Simple" or "Full"
        
        # Stop/Coast state
        self.stop_output_state = "Drive"  # "Drive" or "Coast"
        self.stop_pin_value = config.INITIAL_STOP_OUTPUT  # HIGH (True) = Drive
        
        # Brake state
        self.brake_output_state = "Brake Off"  # "Brake" or "Brake Off"
        self.brake_pin_value = config.INITIAL_BRAKE_OUTPUT  # HIGH (True) = active
        
        # Direction state
        self.direction_pin_value = config.INITIAL_DIRECTION_OUTPUT  # LOW (False) = forward
        
        # Current wheel PWM values
        self.left_pwm = config.INITIAL_LEFT_PWM
        self.right_pwm = config.INITIAL_RIGHT_PWM
        
        # Timing for fail-safe
        self.last_message_time = time.time()
        self.last_joystick_time = time.time()
        self.fail_safe_active = False
        
        # Battery voltage monitoring
        self.battery_6v = 0.0              # Current 6V battery reading
        self.battery_36v = 0.0             # Current 36V battery reading
        self.battery_6v_min = 3.3          # Minimum 6V seen in session
        self.battery_36v_min = 3.3         # Minimum 36V seen in session
        self.last_battery_check = 0.0      # Timestamp of last battery read
        
        # Diagnostic tracking
        self.message_count = 0
        self.message_rate = 0.0            # Messages per second
        self.error_count = 0
        self.error_type = "NONE"           # Most common error type
        self.uptime = 0.0                  # Seconds since startup
    
    def set_throttle_mode(self, mode):
        """
        Set throttle mode.
        Args:
            mode (str): "Simple" or "Full"
        """
        self.throttle_mode = mode
    
    def set_stop_state(self, state):
        """
        Set stop state and pin value.
        Args:
            state (str): "Drive" or "Coast"
        """
        self.stop_output_state = state
        # Drive = HIGH (True), Coast = LOW (False)
        self.stop_pin_value = (state == "Drive")
    
    def set_brake_state(self, state):
        """
        Set brake state and pin value.
        Args:
            state (str): "Brake On" or "Brake Off"
        """
        self.brake_output_state = state
        # Brake On = HIGH (True), Brake Off = LOW (False)
        self.brake_pin_value = (state == "Brake")
    
    def set_direction(self, direction_high):
        """
        Set direction pin value.
        Args:
            direction_high (bool): True = HIGH (backward), False = LOW (forward)
        """
        self.direction_pin_value = direction_high
    
    def set_pwm_values(self, left_pwm, right_pwm):
        """Set current PWM values."""
        self.left_pwm = left_pwm
        self.right_pwm = right_pwm
    
    def update_message_timestamp(self):
        """Update the timestamp of the last received message."""
        self.last_message_time = time.time()
    
    def update_joystick_timestamp(self):
        """Update the timestamp of the last received joystick message."""
        self.last_joystick_time = time.time()
        self.last_message_time = time.time()
    
    def is_fail_safe_timeout(self):
        """
        Check if fail-safe timeout has occurred.
        Returns True if last joystick message was >= 3 seconds ago.
        """
        elapsed = time.time() - self.last_joystick_time
        return elapsed >= config.FAIL_SAFE_TIMEOUT
    
    def get_time_since_last_joystick(self):
        """Get elapsed time since last joystick message."""
        return time.time() - self.last_joystick_time
    
    def update_battery_voltages(self, voltage_6v, voltage_36v):
        """
        Update battery voltage readings.
        
        Args:
            voltage_6v: Current 6V battery voltage (0-3.3V ADC range)
            voltage_36v: Current 36V battery voltage (0-3.3V ADC range)
        """
        self.battery_6v = voltage_6v
        self.battery_36v = voltage_36v
        self.last_battery_check = time.time()
        
        # Track minimum voltages
        if voltage_6v < self.battery_6v_min:
            self.battery_6v_min = voltage_6v
        if voltage_36v < self.battery_36v_min:
            self.battery_36v_min = voltage_36v
    
    def get_battery_status(self):
        """
        Get battery status as a formatted string.
        
        Returns:
            Dict with battery values and warning status
        """
        # Convert ADC readings to actual voltages
        # 6V battery: ADC range 0-3.3V represents 0-7.4V actual
        voltage_6v_actual = (self.battery_6v / config.BATTERY_VOLTAGE_MAX) * 7.4
        
        # 36V battery: ADC range 0-3.3V represents 0-42V actual
        voltage_36v_actual = (self.battery_36v / config.BATTERY_VOLTAGE_MAX) * 42.0
        
        # Check warning status
        warn_6v = self.battery_6v < config.BATTERY_6V_WARN
        warn_36v = self.battery_36v < config.BATTERY_36V_WARN
        critical_6v = self.battery_6v < config.BATTERY_6V_MIN
        critical_36v = self.battery_36v < config.BATTERY_36V_MIN
        
        return {
            'voltage_6v': voltage_6v_actual,
            'voltage_36v': voltage_36v_actual,
            'warn_6v': warn_6v,
            'warn_36v': warn_36v,
            'critical_6v': critical_6v,
            'critical_36v': critical_36v
        }
    
    def __str__(self):
        """String representation of current state."""
        return (
            f"State(mode={self.throttle_mode}, "
            f"stop={self.stop_output_state}, "
            f"brake={self.brake_output_state}, "
            f"direction={'HIGH' if self.direction_pin_value else 'LOW'}, "
            f"pwm_left={self.left_pwm}, "
            f"pwm_right={self.right_pwm})"
        )
