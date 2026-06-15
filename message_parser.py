"""
Message Parser
Parses button and joystick messages from the Sender Unit
"""

import json
import receiver_config as config


class MessageParser:
    """Parses incoming messages from Sender Unit."""
    
    @staticmethod
    def is_joystick_message(msg):
        """
        Determine if a message is a joystick message.
        Joystick messages contain 'xCal:' (possibly wrapped in quotes).
        
        Args:
            msg (bytes, bytearray, or str): The incoming message
            
        Returns:
            bool: True if message is a joystick message
        """
        try:
            # Handle bytes, bytearray, and str
            if isinstance(msg, (bytes, bytearray)):
                msg_str = msg.decode('utf-8')
            else:
                msg_str = msg
            
            # Strip surrounding quotes if present
            msg_str = msg_str.strip('"')
            
            # Check for joystick identifier pattern
            return config.JOYSTICK_MSG_IDENTIFIER in msg_str
        except:
            return False
    
    @staticmethod
    def parse_button_message(msg):
        """
        Parse a button message.
        
        Args:
            msg (bytes, bytearray, or str): The incoming message
            
        Returns:
            str or None: Button message type or None if not recognized
        """
        try:
            # Handle bytes, bytearray, and str
            if isinstance(msg, (bytes, bytearray)):
                msg_str = msg.decode('utf-8')
            else:
                msg_str = msg
            
            # Check for all possible button messages
            button_types = [
                config.BUTTON_AHEAD_FULL,
                config.BUTTON_SIMPLIFY,
                config.BUTTON_STOP_ON,
                config.BUTTON_CONTINUE,
                config.BUTTON_BRAKE,
                config.BUTTON_BRAKE_OFF,
            ]
            
            for button in button_types:
                if button in msg_str:
                    return button
            
            return None
        except:
            return None
    
    @staticmethod
    def parse_joystick_message(msg):
        """
        Parse a joystick message to extract X and Y values.
        Expected format: "xCal: ,{x_final:4}, yCal: ,{y_final:4}"
        Example: "xCal: ,  50, yCal: ,  75"
        Messages may be wrapped in quotes.
        
        Args:
            msg (bytes, bytearray, or str): The incoming message
            
        Returns:
            dict or None: Dictionary with 'x' and 'y' keys, or None if parse fails
        """
        try:
            # Handle bytes, bytearray, and str
            if isinstance(msg, (bytes, bytearray)):
                msg_str = msg.decode('utf-8')
            else:
                msg_str = msg
            
            # Strip surrounding quotes if present
            msg_str = msg_str.strip('"')
            
            x_value = None
            y_value = None
            
            # Try to extract using the format: "xCal: ,{x:4}, yCal: ,{y:4}"
            # X value typically at msg[7:11], Y value at msg[20:24]
            try:
                if len(msg_str) >= 11:
                    x_str = msg_str[7:11].strip()
                    x_value = int(x_str)
            except (ValueError, IndexError):
                pass
            
            try:
                if len(msg_str) >= 24:
                    y_str = msg_str[20:24].strip()
                    y_value = int(y_str)
            except (ValueError, IndexError):
                pass
            
            # If direct extraction failed, try regex/parsing approach
            if x_value is None or y_value is None:
                try:
                    # Try to find xCal: and yCal: patterns
                    x_start = msg_str.find('xCal:')
                    y_start = msg_str.find('yCal:')
                    
                    if x_start >= 0:
                        # Extract numbers after 'xCal:'
                        after_x = msg_str[x_start + 5:].lstrip(' ,')
                        x_str = ''
                        for char in after_x:
                            if char.isdigit() or char == '-':
                                x_str += char
                            elif x_str and not char.isdigit() and char != '-':
                                break
                        if x_str:
                            x_value = int(x_str)
                    
                    if y_start >= 0:
                        # Extract numbers after 'yCal:'
                        after_y = msg_str[y_start + 5:].lstrip(' ,')
                        y_str = ''
                        for char in after_y:
                            if char.isdigit() or char == '-':
                                y_str += char
                            elif y_str and not char.isdigit() and char != '-':
                                break
                        if y_str:
                            y_value = int(y_str)
                except:
                    pass
            
            # Return parsed values if both were found
            if x_value is not None and y_value is not None:
                # Clamp to valid range (-100 to 100)
                x_value = max(-100, min(100, x_value))
                y_value = max(-100, min(100, y_value))
                
                return {'x': x_value, 'y': y_value}
            
            return None
        except:
            return None
    
    @staticmethod
    def parse_message(msg):
        """
        Parse an incoming message and determine its type.
        
        Args:
            msg (bytes or str): The incoming message
            
        Returns:
            dict: Message data with 'type' key and appropriate content
                  - {'type': 'button', 'button': <button_type>}
                  - {'type': 'joystick', 'x': <x>, 'y': <y>}
                  - {'type': 'unknown'}
        """
        if MessageParser.is_joystick_message(msg):
            joystick_data = MessageParser.parse_joystick_message(msg)
            if joystick_data:
                return {
                    'type': 'joystick',
                    'x': joystick_data['x'],
                    'y': joystick_data['y']
                }
        
        button = MessageParser.parse_button_message(msg)
        if button:
            return {
                'type': 'button',
                'button': button
            }
        
        return {'type': 'unknown'}
