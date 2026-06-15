"""
GPIO and PWM Manager
Handles pin initialization and PWM control for motor drivers
"""

from machine import Pin, PWM
import receiver_config as config


class GPIOManager:
    """Manages all GPIO pins and PWM outputs for motor control."""
    
    def __init__(self):
        """Initialize all GPIO pins and PWM objects."""
        # Boolean outputs (digital pins)
        self.stop_pin = Pin(config.PIN_STOP, Pin.OUT)
        self.direction_pin = Pin(config.PIN_DIRECTION, Pin.OUT,)
        self.brake_pin = Pin(config.PIN_BRAKE, Pin.OUT)
        
        # PWM outputs for wheel drivers
        self.pwm_left = PWM(Pin(config.PIN_PWM_LEFT))
        self.pwm_right = PWM(Pin(config.PIN_PWM_RIGHT))
        
        # Initialize frequency for both PWM outputs
        self.pwm_left.freq(config.PWM_FREQUENCY)
        self.pwm_right.freq(config.PWM_FREQUENCY)
        
        self.initialize()
    
    def initialize(self):
        """Set all outputs to initial values per FRD."""
        # Set boolean outputs
        self.set_stop(config.INITIAL_STOP_OUTPUT)
        self.set_direction(config.INITIAL_DIRECTION_OUTPUT)
        self.set_brake(config.INITIAL_BRAKE_OUTPUT)
        
        # Set PWM to initial values
        self.set_pwm_duty(config.INITIAL_LEFT_PWM, config.INITIAL_RIGHT_PWM)
    
    def set_stop(self, state):
        """
        Set Stop output.
        Args:
            state (bool): True = HIGH (inactive), False = LOW (active)
        """
        self.stop_pin.value(1 if state else 0)
    
    def set_direction(self, state):
        """
        Set Direction output.
        Args:
            state (bool): True = HIGH (backward), False = LOW (forward)
        """
        self.direction_pin.value(1 if state else 0)
    
    def set_brake(self, state):
        """
        Set Brake output.
        Args:
            state (bool): True = HIGH (active/braking), False = LOW (inactive)
        """
        self.brake_pin.value(1 if state else 0)
    
    def set_pwm_duty(self, left_duty, right_duty):
        """
        Set PWM duty cycle for both wheels.
        Args:
            left_duty (int): Left wheel duty cycle (0-100)
            right_duty (int): Right wheel duty cycle (0-100)
        """
        # Clamp values to valid range
        left_duty = max(0, min(100, left_duty))
        right_duty = max(0, min(100, right_duty))
        print('0000000000000000000')
        print('left', left_duty, 'right', right_duty)
        print('000000000000000000')        
        # Set duty cycle (0-1023 maps to 0-100%)
        self.pwm_left.duty(int(left_duty * 10.23))
        self.pwm_right.duty(int(right_duty * 10.23))
    
    def set_left_pwm(self, duty):
        """Set left wheel PWM duty cycle."""
        duty = max(0, min(100, duty))
        self.pwm_left.duty(int(duty * 10.23))
    
    def set_right_pwm(self, duty):
        """Set right wheel PWM duty cycle."""
        duty = max(0, min(100, duty))
        self.pwm_right.duty(int(duty * 10.23))
    
    def stop_wheels(self):
        """Emergency stop: apply brake and set duty to zero."""
        self.set_brake(True)  # Activate brake (HIGH)
        self.set_pwm_duty(0, 0)
