"""
Receiver Main Application
Implements the complete receiver control system with fail-safe mechanism
"""

import time
from machine import ADC, Pin
from gpio_manager import GPIOManager
from state_manager import ReceiverState
from message_parser import MessageParser
from motor_controller import MotorController
from espnow_manager import ESPNowManager
import receiver_config as config


class ReceiverApplication:
    """Main receiver application with message handling and fail-safe."""
    
    def __init__(self):
        """Initialize the receiver application."""
        print("Initializing Receiver Unit...")
        
        # Initialize hardware and state
        self.gpio = GPIOManager()
        self.state = ReceiverState()
        
        # Initialize battery voltage monitoring
        self.adc_6v = ADC(Pin(34))          # GPIO34 for 6V battery
        self.adc_36v = ADC(Pin(35))         # GPIO35 for 36V motor battery
        self.adc_6v.atten(ADC.ATTN_11DB)    # Configure for 0-3.3V range
        self.adc_36v.atten(ADC.ATTN_11DB)
        
        # Peer MAC address for ESP-NOW communication
        PEER_MAC = b'8\x18+0\x8a\xf0'
        
        # Initialize ESP-NOW with peer MAC and callback
        self.espnow = ESPNowManager(
            message_callback=self._handle_peer_message,
            peer_mac=PEER_MAC
        )
        
        print("Receiver initialization complete")
        print(f"Initial state: {self.state}")
    
    def _handle_peer_message(self, msg, mac_address):
        """
        Callback for peer messages received via ESP-NOW.
        Delegates to _on_message_received() for unified message handling.
        
        Args:
            msg (bytes): The received message
            mac_address (bytes): MAC address of peer
        """
        self._on_message_received(msg, mac_address)
    
    def _on_message_received(self, msg, mac_address):
        """
        Callback when a message is received from Sender.
        
        Args:
            msg (bytes): The received message
            mac_address (bytes): MAC address of sender
        """
        try:
            # Debug: Show raw message
            print(f"Raw message: {repr(msg)}")
            
            # Parse the message
            parsed = MessageParser.parse_message(msg)
            print(f"Parsed: {parsed}")
            
            if parsed['type'] == 'button':
                print(f"→ Button: {parsed['button']}")
                self._handle_button_message(parsed['button'])
            elif parsed['type'] == 'joystick':
                x = parsed['x']
                y = parsed['y']
                print(f"→ Joystick: x={x}, y={y}")
                print(f"→ Calling _handle_joystick_message({x}, {y})")
                self._handle_joystick_message(x, y)
            else:
                print(f"⚠ Unknown: {parsed}")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    def _send_status_to_sender(self):
        """Send current status back to Sender."""
        try:
            # Verify espnow is properly initialized
            if self.espnow is None:
                print("ERROR: ESP-NOW manager is None")
                return
            
            if not hasattr(self.espnow, 'is_initialized'):
                print(f"ERROR: ESP-NOW manager has no is_initialized method")
                return
            
            if not self.espnow.is_initialized():
                print("ERROR: ESP-NOW not initialized")
                return
            
            status_msg = {
                'throttle': self.state.throttle_mode,
                'L_pwm': self.state.left_pwm,
                'R_pwm': self.state.right_pwm,
                'msgT': self.state.last_message_time,
                'fail': self.state.is_fail_safe_timeout(),
                'dir': 'F' if self.state.direction_pin_value else 'B',
                'joyT': self.state.last_joystick_time,
                'b6v': round(self.state.battery_6v, 2),
                'b42v': round(self.state.battery_36v, 2),
                'bwn6': self.state.battery_6v < config.BATTERY_6V_WARN,
                'bwn4': self.state.battery_36v < config.BATTERY_36V_WARN,
                'crit6': self.state.battery_6v < config.BATTERY_6V_MIN,
                'crit4': self.state.battery_36v < config.BATTERY_36V_MIN,
            }
            
            # Send as JSON
            import ujson
            status_json = ujson.dumps(status_msg)
            success = self.espnow.send_to_peer(status_json.encode('utf-8'))
            if success:
                print(f"Status sent: {status_json}")
            else:
                print("Failed to send status via ESP-NOW")
        except Exception as e:
            print(f"Error sending status: {e}")
    
    def _handle_button_message(self, button_msg):
        """Handle button messages from Sender."""
        print(f"Button: {button_msg}")
        
        # Reset fail-safe timer
        self.state.update_message_timestamp()
        
        # Handle throttle mode messages
        if button_msg == config.BUTTON_AHEAD_FULL:
            if self.state.throttle_mode == "Simple":
                self.state.set_throttle_mode("Full")
                print(config.PRINT_FULL)
        
        elif button_msg == config.BUTTON_SIMPLIFY:
            if self.state.throttle_mode == "Full":
                self.state.set_throttle_mode("Simple")
                print(config.PRINT_SIMPLE)
        
        # Handle stop messages
        elif button_msg == config.BUTTON_STOP_ON:
            self.state.set_stop_state("Coast")
            self.gpio.set_stop(False)  # LOW = active
            print(config.PRINT_COAST)
            self._send_status_to_sender()  # Send status when Stop pressed
        
        elif button_msg == config.BUTTON_CONTINUE:
            self.state.set_stop_state("Drive")
            self.gpio.set_stop(True)  # HIGH = inactive
            print(config.PRINT_DRIVE)
        
        # Handle brake messages
        elif button_msg == config.BUTTON_BRAKE:
            self.state.set_brake_state("Brake")
            self.gpio.set_brake(True)  # HIGH = active/braking
            print(config.PRINT_BRAKE)
        
        elif button_msg == config.BUTTON_BRAKE_OFF:
            self.state.set_brake_state("Brake Off")
            self.gpio.set_brake(False)  # LOW = inactive
            print(config.PRINT_BRAKE_OFF)
    
    def _handle_joystick_message(self, x, y):
        """Handle joystick messages from Sender."""
        # Reset fail-safe timer
        self.state.update_joystick_timestamp()
        
        # Process joystick to calculate motor control
        motor_result = MotorController.process_joystick(self.state, x, y)
        
        # Update state
        self.state.set_direction(motor_result['direction_high'])
        self.state.set_pwm_values(motor_result['left_pwm'], motor_result['right_pwm'])
        
        # Apply to hardware
        self.gpio.set_direction(motor_result['direction_high'])
        self.gpio.set_pwm_duty(motor_result['left_pwm'], motor_result['right_pwm'])
    
    def _handle_fail_safe_timeout(self):
        """Handle fail-safe timeout - emergency stop."""
        print(config.PRINT_CONNECTION_FAILED)
        
        # Apply brake to both wheels
        self.gpio.set_brake(True)  # Activate brake (HIGH)
        self.state.set_brake_state("Brake")
        
        # Reset PWM duty cycle to zero
        self.gpio.set_pwm_duty(0, 0)
        self.state.set_pwm_values(0, 0)
    
    def read_battery_voltages(self):
        """
        Read battery voltage ADC values.
        
        Returns:
            Dict with 'voltage_6v' and 'voltage_36v' keys (ADC range 0-3.3V)
        """
        try:
            # Read ADC values (0-4095 range)
            adc_6v_raw = self.adc_6v.read()
            adc_36v_raw = self.adc_36v.read()
            
            # Convert to voltage (0-3.3V range)
            voltage_6v = (adc_6v_raw / config.BATTERY_ADC_MAX) * config.BATTERY_VOLTAGE_MAX
            voltage_36v = (adc_36v_raw / config.BATTERY_ADC_MAX) * config.BATTERY_VOLTAGE_MAX
            
            # Update state
            self.state.update_battery_voltages(voltage_6v, voltage_36v)
            
            # Check and print threshold warnings
            status = self.state.get_battery_status()
            if status['critical_6v']:
                print(f"CRITICAL: 6V battery low! {status['voltage_6v']:.1f}V")
            elif status['warn_6v']:
                print(f"WARN: 6V battery {status['voltage_6v']:.1f}V")
            if status['critical_36v']:
                print(f"CRITICAL: 36V battery low! {status['voltage_36v']:.1f}V")
            elif status['warn_36v']:
                print(f"WARN: 36V battery {status['voltage_36v']:.1f}V")

            return {
                'voltage_6v': voltage_6v,
                'voltage_36v': voltage_36v,
                'raw_6v': adc_6v_raw,
                'raw_36v': adc_36v_raw
            }
        except Exception as e:
            print(f"Battery read error: {e}")
            return None
    
    def run(self):
        """
        Main application loop with fail-safe monitoring.
        Call this in a loop or use it as the main entry point.
        """
        if not self.espnow.is_initialized():
            print("ERROR: ESP-NOW not initialized!")
            return False
        
        print("Receiver running. Waiting for messages...")
        
        # Read battery on startup to confirm ADC is working
        print("Initial battery check...")
        self.read_battery_voltages()
        
        # Initialize battery check timing
        last_battery_check = time.time()
        
        try:
            while True:
                current_time = time.time()
                
                # Check battery voltage every BATTERY_CHECK_INTERVAL seconds
                if current_time - last_battery_check >= config.BATTERY_CHECK_INTERVAL:
                    battery_data = self.read_battery_voltages()
                    if battery_data:
                        print(f"Battery: 6V={battery_data['voltage_6v']:.2f}V, 36V={battery_data['voltage_36v']:.2f}V")
                    last_battery_check = current_time
                
                # Check fail-safe timeout
                if self.state.is_fail_safe_timeout():
                    if not hasattr(self, '_fail_safe_activated'):
                        self._fail_safe_activated = True
                        self._handle_fail_safe_timeout()
                else:
                    # Connection is active
                    if hasattr(self, '_fail_safe_activated') and self._fail_safe_activated:
                        # Connection recovered - reset fail-safe
                        self._fail_safe_activated = False
                        # Resume normal operation by deactivating brake
                        self.gpio.set_brake(False)  # Deactivate brake (LOW)
                        self.state.set_brake_state("Brake Off")
                
                # Small delay to prevent CPU spinning
                time.sleep(0.01)
        
        except KeyboardInterrupt:
            print("Receiver stopped by user")
            self._shutdown()
            return True
        
        except Exception as e:
            print(f"Receiver error: {e}")
            self._shutdown()
            return False
    
    def _shutdown(self):
        """Graceful shutdown of receiver."""
        print("Shutting down receiver...")
        self.gpio.stop_wheels()  # Emergency stop
        print("Receiver shutdown complete")


def main():
    """Entry point for the receiver application."""
    receiver = ReceiverApplication()
    receiver.run()


if __name__ == "__main__":
    main()
