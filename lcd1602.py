"""
LCD1602 I2C Display Driver
Provides interface to control 16x2 LCD display via I2C (0x3F)
"""

from machine import I2C, Pin
import time


class LCD1602:
    """LCD1602 display driver for I2C interface."""
    
    # I2C LCD commands
    LCD_CLEARDISPLAY = 0x01
    LCD_RETURNHOME = 0x02
    LCD_ENTRYMODESET = 0x04
    LCD_DISPLAYCONTROL = 0x08
    LCD_CURSORSHIFT = 0x10
    LCD_FUNCTIONSET = 0x20
    LCD_SETCGRAMADDR = 0x40
    LCD_SETDDRAMADDR = 0x80
    
    # Flags for display control
    LCD_DISPLAYON = 0x04
    LCD_DISPLAYOFF = 0x00
    LCD_CURSORON = 0x02
    LCD_CURSOROFF = 0x00
    LCD_BLINKON = 0x01
    LCD_BLINKOFF = 0x00
    
    # Flags for entry mode
    LCD_ENTRYRIGHT = 0x00
    LCD_ENTRYLEFT = 0x02
    LCD_ENTRYSHIFTINCREMENT = 0x01
    LCD_ENTRYSHIFTDECREMENT = 0x00
    
    # Flags for function set
    LCD_8BITMODE = 0x10
    LCD_4BITMODE = 0x00
    LCD_2LINE = 0x08
    LCD_1LINE = 0x00
    LCD_5x10DOTS = 0x04
    LCD_5x8DOTS = 0x00
    
    # Backlight control
    LCD_BACKLIGHT = 0x08
    LCD_NOBACKLIGHT = 0x00
    
    # I2C expander bit positions
    RS = 0  # Register select
    RW = 1  # Read/Write
    EN = 2  # Enable
    BL = 3  # Backlight
    
    def __init__(self, i2c_addr=0x27, sda_pin=21, scl_pin=23):
        """
        Initialize LCD1602 display.
        
        Args:
            i2c_addr: I2C address of LCD (default 0x3F)
            sda_pin: SDA pin number (default 21)
            scl_pin: SCL pin number (default 23)
        """
        self.i2c_addr = i2c_addr
        self.i2c = I2C(1, scl=Pin(scl_pin), sda=Pin(sda_pin), freq=400000)
        self.backlight_state = self.LCD_BACKLIGHT
        self.current_line = [" " * 16, " " * 16]
        
        # Initialize display
        self._init_display()
        self.clear()
    
    def _write_byte(self, byte, mode=0):
        """Write a byte to I2C with mode flag."""
        if mode == 1:  # Data mode
            byte |= (1 << self.RS)
        byte |= self.backlight_state
        
        try:
            self.i2c.writeto(self.i2c_addr, bytes([byte]))
        except Exception as e:
            print(f"I2C write error: {e}")
    
    def _pulse_enable(self, byte):
        """Pulse enable pin to latch data."""
        self._write_byte(byte | (1 << self.EN))
        time.sleep_us(1)
        self._write_byte(byte & ~(1 << self.EN))
        time.sleep_us(50)
    
    def _write_nibble(self, nibble):
        """Write 4-bit nibble."""
        self._pulse_enable(nibble)
    
    def _write_command(self, cmd):
        """Write command to LCD."""
        self._write_nibble(cmd & 0xF0)
        self._write_nibble((cmd << 4) & 0xF0)
        time.sleep_ms(2)
    
    def _write_data(self, data):
        """Write data to LCD."""
        byte_high = (data & 0xF0) | (1 << self.RS)
        byte_low = ((data << 4) & 0xF0) | (1 << self.RS)
        
        self._pulse_enable(byte_high)
        self._pulse_enable(byte_low)
        time.sleep_ms(2)
    
    def _init_display(self):
        """Initialize LCD in 4-bit mode."""
        time.sleep_ms(40)
        
        # Initialize in 8-bit mode first
        self._write_nibble(0x30)
        time.sleep_ms(5)
        self._write_nibble(0x30)
        time.sleep_ms(1)
        self._write_nibble(0x30)
        time.sleep_ms(1)
        
        # Set 4-bit mode
        self._write_nibble(0x20)
        time.sleep_ms(1)
        
        # Configure display
        self._write_command(self.LCD_FUNCTIONSET | self.LCD_4BITMODE | self.LCD_2LINE | self.LCD_5x8DOTS)
        self._write_command(self.LCD_DISPLAYCONTROL | self.LCD_DISPLAYON | self.LCD_CURSOROFF | self.LCD_BLINKOFF)
        self._write_command(self.LCD_ENTRYMODESET | self.LCD_ENTRYLEFT | self.LCD_ENTRYSHIFTDECREMENT)
    
    def clear(self):
        """Clear the display and reset cursor."""
        self._write_command(self.LCD_CLEARDISPLAY)
        self.current_line = [" " * 16, " " * 16]
        time.sleep_ms(2)
    
    def home(self):
        """Move cursor to home position."""
        self._write_command(self.LCD_RETURNHOME)
        time.sleep_ms(2)
    
    def set_cursor(self, line, position):
        """
        Set cursor position.
        
        Args:
            line: 0 or 1 (first or second line)
            position: 0-15 (column position)
        """
        if line == 0:
            addr = 0x00
        else:
            addr = 0x40
        
        self._write_command(self.LCD_SETDDRAMADDR | (addr + position))
    
    def display_line(self, line, text):
        """
        Display text on specified line.
        
        Args:
            line: 0 or 1
            text: String to display (will be truncated to 16 chars)
        """
        # Truncate or pad to 16 characters
        text = str(text)[:16]
        # Pad with spaces to 16 characters
        text = text + (" " * (16 - len(text)))
        self.current_line[line] = text
        
        self.set_cursor(line, 0)
        for char in text:
            self._write_data(ord(char))
    
    def backlight_on(self):
        """Turn on backlight."""
        self.backlight_state = self.LCD_BACKLIGHT
    
    def backlight_off(self):
        """Turn off backlight."""
        self.backlight_state = self.LCD_NOBACKLIGHT
    
    def get_current_lines(self):
        """Return the current text on both lines."""
        return self.current_line
