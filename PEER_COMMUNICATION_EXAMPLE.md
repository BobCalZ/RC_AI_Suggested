# ESP-NOW Peer Communication Example

## Using the Specific Peer MAC Address

The `espnow_manager.py` has been updated to support a default peer configuration for simplified communication.

### Configuration in main.py

```python
from espnow_manager import ESPNowManager

# Define the peer MAC address
PEER_MAC = b'8\x18+0\x8a\xf0'

# Callback function to handle received messages
def handle_message(msg_data, mac_address):
    print(f"Received from {mac_address}: {msg_data}")

# Initialize the manager with the default peer
manager = ESPNowManager(message_callback=handle_message, peer_mac=PEER_MAC)

# Verify initialization
if manager.is_initialized():
    print("ESP-NOW ready for communication")
else:
    print("Failed to initialize ESP-NOW")
```

### Sending Messages

#### To the Default Peer (Simplified)
```python
# Send to the default peer using the new send_to_peer() method
message = b"Hello from ESP32"
if manager.send_to_peer(message):
    print("Message sent to peer")
else:
    print("Failed to send message")
```

#### To Any Peer (Original Method)
```python
# Send to a specific MAC address
message = b"Custom message"
if manager.send_message(PEER_MAC, message):
    print("Message sent")
else:
    print("Failed to send message")
```

### Receiving Messages

Messages are automatically handled by the callback function provided during initialization:

```python
def handle_message(msg_data, mac_address):
    print(f"Message from {mac_address}: {msg_data}")
    # Process the message here
```

### Adding Additional Peers

If you need to communicate with other peers besides the default:

```python
# Add another peer manually
other_peer = b'AA\xBB\xCC\xDD\xEE'
manager.add_peer(other_peer)

# Send to the other peer
manager.send_message(other_peer, b"Message to other peer")
```

## Key Changes

1. **New Parameter**: `peer_mac` parameter in `ESPNowManager.__init__()`
2. **New Method**: `send_to_peer(message)` - simplified sending to the default peer
3. **Auto-Registration**: The default peer is automatically added during initialization
4. **Backward Compatible**: All existing code using `send_message()` continues to work

## MAC Address Format

The MAC address `b'8\x18+0\x8a\xf0'` is in binary format (6 bytes):
- Raw bytes: `0x38, 0x18, 0x2B, 0x30, 0x8A, 0xF0`
- Human-readable: `38:18:2B:30:8A:F0`
