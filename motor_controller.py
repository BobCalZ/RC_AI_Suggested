"""
Motor Control Logic
Implements Simple and Full throttle mode algorithms with turn calculations
"""

import receiver_config as config


class MotorController:
    """Handles motor control logic for both throttle modes."""
    
    @staticmethod
    def process_joystick(state, x, y):
        """
        Process joystick message and calculate PWM values.
        
        Args:
            state: ReceiverState object
            x (int): Joystick X value (-100 to 100)
            y (int): Joystick Y value (-100 to 100)
            
        Returns:
            dict: {'left_pwm': <value>, 'right_pwm': <value>, 'direction_high': bool}
        """
        global left_pwm, right_pwm, base_pwm
        if state.throttle_mode == "Simple":
            return MotorController.process_simple_throttle(state, x, y)
        else:  # Full
            return MotorController.process_full_throttle(state, x, y)
    
    @staticmethod
    def process_simple_throttle(state, x, y):
        """
        Process joystick in Simple Throttle Mode.
        Uses preset speeds and turns.
        """
        result = {'left_pwm': 0, 'right_pwm': 0, 'direction_high': True}
        
        # Determine direction and base speed
        if y > config.SIMPLE_FORWARD_THRESHOLD:
            # Moving forward
            result['direction_high'] = True  # Direction LOW for forward
            base_pwm = config.SIMPLE_FORWARD_DUTY
            is_moving = True
        elif y < config.SIMPLE_BACKWARD_THRESHOLD:
            # Moving backward
            result['direction_high'] = False  # Direction LOW for backward
            base_pwm = config.SIMPLE_BACKWARD_DUTY
            is_moving = True
        else:
            # Not moving forward or backward
            base_pwm = 0
            is_moving = False
            result['direction_high'] = True
        
        # Process turns
        if is_moving:
            # Vehicle is moving - apply moving turns
            result = MotorController._apply_simple_moving_turn(result, x, y, base_pwm)
        else:
            # Vehicle is stopped - apply standing turns or zero PWM
            result = MotorController._apply_simple_standing_turn(result, x, y)
        
        return result
    
    @staticmethod
    def _apply_simple_standing_turn(result, x, y):
        """
        Apply standing turn logic in Simple mode.
        Vehicle is not moving forward or backward.
        """
        # Check if we're in a position to do standing turns
        # Standing turns only when Y is in the "no-move" zone
        
        direction_high = result['direction_high']
        
        if y > 0 and y < config.SIMPLE_FORWARD_THRESHOLD:
            # Positive Y but not enough for forward - can do standing turns with direction HIGH
            direction_high = True
            
            if x > config.SIMPLE_STANDING_RIGHT_THRESHOLD:
                # Standing right turn - left wheel moves, right stays at 0
                result['left_pwm'] = config.SIMPLE_STANDING_TURN_DUTY
                result['right_pwm'] = 0
            elif x < config.SIMPLE_STANDING_LEFT_THRESHOLD:
                # Standing left turn - right wheel moves, left stays at 0
                result['left_pwm'] = 0
                result['right_pwm'] = config.SIMPLE_STANDING_TURN_DUTY
            else:
                result['left_pwm'] = 0
                result['right_pwm'] = 0
        
        elif y < 0 and y > config.SIMPLE_BACKWARD_THRESHOLD:
            # Negative Y but not enough for backward - can do standing turns with direction LOW
            direction_high = False
            
            if x > config.SIMPLE_STANDING_RIGHT_THRESHOLD:
                # Standing right turn - left wheel moves, right stays at 0
                result['left_pwm'] = config.SIMPLE_STANDING_TURN_DUTY
                result['right_pwm'] = 0
            elif x < config.SIMPLE_STANDING_LEFT_THRESHOLD:
                # Standing left turn - right wheel moves, left stays at 0
                result['left_pwm'] = 0
                result['right_pwm'] = config.SIMPLE_STANDING_TURN_DUTY
            else:
                result['left_pwm'] = 0
                result['right_pwm'] = 0
        
        else:
            # Y = 0 or in dead zone, no turns
            result['left_pwm'] = 0
            result['right_pwm'] = 0
        
        result['direction_high'] = direction_high
        return result
    
    @staticmethod
    def _apply_simple_moving_turn(result, x, y, base_pwm):
        """
        Apply moving turn logic in Simple mode.
        Vehicle is moving forward or backward.
        """
        if x == 0:
            # No turn
            result['left_pwm'] = base_pwm
            result['right_pwm'] = base_pwm
        elif x > config.SIMPLE_MOVING_RIGHT_THRESHOLD:
            # Right turn - reduce right wheel
            reduction_percent = abs(x) / 100.0
            right_pwm = base_pwm * (1 - reduction_percent)
            result['left_pwm'] = base_pwm
            result['right_pwm'] = int(right_pwm)
        elif x < config.SIMPLE_MOVING_LEFT_THRESHOLD:
            # Left turn - reduce left wheel
            reduction_percent = abs(x) / 100.0
            left_pwm = base_pwm * (1 - reduction_percent)
            result['left_pwm'] = int(left_pwm)
            result['right_pwm'] = base_pwm
        else:
            # X in dead zone
            result['left_pwm'] = base_pwm
            result['right_pwm'] = base_pwm
        
        return result
    
    @staticmethod
    def process_full_throttle(state, x, y):
        """
        Process joystick in Full Throttle Mode.
        Uses real-time speed control and calibration multiplier.
        """
        result = {'left_pwm': 0, 'right_pwm': 0, 'direction_high': True}
        global left_pwm, right_pwm, base_pwm
        if y > config.FULL_FORWARD_THRESHOLD:
            # Moving forward
            result['direction_high'] = True  # Direction LOW for forward
            
            # Convert Y to PWM using calibration multiplier
            base_pwm = int(y * config.FULL_CALIBRATION_MULTIPLIER)
            base_pwm = min(20, base_pwm)  # Cap at 100
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('FULL_FORWARD', base_pwm)
            print('XXXXXXXXXXXXXXXXXXXX')

            # Apply turns
            if x == 0:
                # No turn
                result['left_pwm'] = base_pwm
                result['right_pwm'] = base_pwm
            elif x > 0:
                # Right turn - reduce right wheel by x%
                reduction_percent = x / 100.0
                right_pwm = base_pwm * (1 - reduction_percent)
                result['left_pwm'] = base_pwm
                result['right_pwm'] = int(right_pwm)              
            else:  # x < 0
                # Left turn - reduce left wheel by |x|%
                reduction_percent = abs(x) / 100.0
                left_pwm = base_pwm * (1 - reduction_percent)
                result['left_pwm'] = int(left_pwm)
                result['right_pwm'] = base_pwm
            print(left_pwm, base_pwm, 'FWD')            
                        
        elif y < config.FULL_BACKWARD_THRESHOLD:
            # Moving backward
            result['direction_high'] = False  # Direction LOW for backward
            
            # Convert Y to PWM using calibration multiplier and backward factor
            # Y is negative, so abs(y)
            base_pwm = int(abs(y) * config.FULL_CALIBRATION_MULTIPLIER * config.FULL_BACKWARD_SPEED_FACTOR)
            base_pwm = min(20, base_pwm)
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('FULL_REVERSE', base_pwm)
            print('XXXXXXXXXXXXXXXXXXXX')

            # Apply turns - opposite logic for backward
            if x == 0:
                # No turn
                result['left_pwm'] = base_pwm
                result['right_pwm'] = base_pwm
            elif x > 0:
                # Right turn - reduce right wheel by x%
                reduction_percent = x / 100.0
                right_pwm = base_pwm * (1 - reduction_percent)
                result['left_pwm'] = base_pwm
                result['right_pwm'] = int(right_pwm)              
            else:  # x < 0
                # Left turn - reduce left wheel by |x|%
                reduction_percent = abs(x) / 100.0
                left_pwm = base_pwm * (1 - reduction_percent)
                result['left_pwm'] = int(left_pwm)
                result['right_pwm'] = base_pwm
            print(left_pwm, base_pwm, 'FWD')                        
        elif abs(y) < config.FULL_FORWARD_THRESHOLD:  # y == 0
            # Standing (not moving)
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('XXXXXXXXXXXXXXXXXXXX')
            print('NOT_MOVING')
            print('XXXXXXXXXXXXXXXXXXXX')

            if x > 0:
                # Right turn - send x to left wheel
                left_pwm = x * config.FULL_CALIBRATION_MULTIPLIER
                result['left_pwm'] = min(20, left_pwm)
                result['right_pwm'] = 0
                result['direction_high'] = True
            elif x < 0:
                # Left turn - send |x| to right wheel
                result['left_pwm'] = 0
                right_pwm = abs(x) * config.FULL_CALIBRATION_MULTIPLIER
                result['right_pwm'] = min(20, right_pwm)
                result['direction_high'] = True

            else:
                # No motion
                result['left_pwm'] = 0
                result['right_pwm'] = 0
#            print(left_pwm, right_pwm, "STAND")            

        return result
''' Old logic
            elif x > 0:
                # Right turn - increase right wheel by x%
                increase_percent = x / 100.0
                right_pwm = base_pwm * (1 + increase_percent)
                right_pwm = min(20, right_pwm)
                result['left_pwm'] = base_pwm
                result['right_pwm'] = int(right_pwm)
            else:  # x < 0
                # Left turn - increase left wheel by |x|%
                increase_percent = abs(x) / 100.0
                left_pwm = base_pwm * (1 + increase_percent)
                left_pwm = min(20, left_pwm)
                result['left_pwm'] = int(left_pwm)
                result['right_pwm'] = base_pwm
            print(left_pwm, right_pwm, base_pwm, 'REV')            
'''
        

