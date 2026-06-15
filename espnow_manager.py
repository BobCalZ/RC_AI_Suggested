"""
ESP-NOW Setup and Message Handler
Initializes ESP-NOW communication and handles incoming messages from Sender
"""

import espnow
import network
import receiver_config as config


class ESPNowManager:
    """Manages ESP-NOW communication."""
    
    def __init__(self, message_callback=None, peer_mac=None):
        """
        Initialize ESP-NOW communication.
        
        Args:
            message_callback: Function to call when a message is received.
                            Should accept (msg_data, mac_address) as parameters.
            peer_mac: Default peer MAC address (6 bytes) for simplified sending.
        """
        self.message_callback = message_callback
        self.peer_mac = peer_mac
        self.esp_now = None
        self.initialized = False
        
        self._setup_wifi()
        self._setup_espnow()
    
    def _setup_wifi(self):
        """Initialize WiFi in station mode (required for ESP-NOW)."""
        try:
            # Start WiFi interface in station mode
            sta = network.WLAN(network.STA_IF)
            sta.active(True)
            self.wifi = sta
            print("WiFi interface activated")
        except Exception as e:
            print(f"WiFi setup error: {e}")
    
    def _setup_espnow(self):
        """Initialize ESP-NOW protocol."""
        try:
            # Initialize ESP-NOW
            self.esp_now = espnow.ESPNow()
            self.esp_now.active(True)
            
            # Mark as initialized before adding peer
            self.initialized = True
            
            # Add default peer if provided
            if self.peer_mac:
                self.add_peer(self.peer_mac)
            
            # Set up message receive callback
            if self.message_callback:
                self.esp_now.irq(self._handle_receive)
            
            print("ESP-NOW initialized successfully")
        except Exception as e:
            print(f"ESP-NOW initialization error: {e}")
            self.initialized = False
    
    def _handle_receive(self, esp_now_obj):
        """
        Internal handler called when ESP-NOW receives a message.
        
        Args:
            esp_now_obj: The ESP-NOW object
        """
        try:
            # Receive all pending messages
            while True:
                try:
                    mac, msg = self.esp_now.irecv(0)  # Non-blocking receive
                    if mac is None:
                        break
                    
                    # Call the user-provided callback
                    if self.message_callback:
                        self.message_callback(msg, mac)
                except OSError:
                    # No more messages
                    break
        except Exception as e:
            print(f"Message receive error: {e}")
    
    def send_message(self, mac_address, message):
        """
        Send a message via ESP-NOW.
        
        Args:
            mac_address (bytes): MAC address of receiver (6 bytes)
            message (bytes): Message to send
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if self.esp_now and self.initialized:
                self.esp_now.send(mac_address, message)
                return True
        except Exception as e:
            print(f"Send message error: {e}")
        
        return False
    
    def send_to_peer(self, message):
        """
        Send a message to the default peer.
        
        Args:
            message (bytes): Message to send
            
        Returns:
            bool: True if successful, False otherwise
        """
        if self.peer_mac is None:
            print("No default peer configured")
            return False
        
        return self.send_message(self.peer_mac, message)
    
    def add_peer(self, mac_address):
        """
        Add a peer MAC address for ESP-NOW communication.
        
        Args:
            mac_address (bytes): MAC address to add (6 bytes)
            
        Returns:
            bool: True if successful
        """
        try:
            if self.esp_now and self.initialized:
                self.esp_now.add_peer(mac_address)
                return True
        except Exception as e:
            print(f"Add peer error: {e}")
        
        return False
    
    def is_initialized(self):
        """Check if ESP-NOW is properly initialized."""
        return self.initialized
