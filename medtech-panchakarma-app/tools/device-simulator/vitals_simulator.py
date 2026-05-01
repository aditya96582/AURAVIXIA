#!/usr/bin/env python3
"""
AyurSutra Care - Vitals Device Simulator
Simulates USB CDC serial communication for development and testing
"""

import serial
import time
import struct
import random
import threading
import argparse
import logging
from datetime import datetime
from typing import Optional, Tuple
import math

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class VitalsSimulator:
    """Simulates a vitals monitoring device over USB CDC serial"""
    
    # Protocol constants
    HEADER_BYTE_1 = 0xAA
    HEADER_BYTE_2 = 0x55
    
    # Command types
    CMD_START_VITALS = 0x04
    CMD_STOP_VITALS = 0x05
    CMD_DEVICE_STATUS = 0x02
    CMD_CALIBRATE = 0x03
    
    # Response types
    RESP_ACK = 0x06
    RESP_NAK = 0x15
    RESP_VITALS_DATA = 0x10
    RESP_DEVICE_STATUS = 0x11
    
    def __init__(self, port: str, baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn: Optional[serial.Serial] = None
        self.is_streaming = False
        self.sequence_number = 0
        self.streaming_thread: Optional[threading.Thread] = None
        
        # Simulation parameters
        self.base_heart_rate = 75
        self.base_spo2 = 98
        self.heart_rate_variation = 10
        self.spo2_variation = 2
        self.ecg_frequency = 1.2  # Hz for ECG simulation
        self.sampling_rate = 100  # Hz
        
        # Device info
        self.device_serial = "AYUR001234567890"
        self.firmware_version = "1.0.0"
        self.battery_level = 85
        
    def connect(self) -> bool:
        """Connect to serial port"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1.0
            )
            logger.info(f"Connected to {self.port} at {self.baudrate} baud")
            return True
        except serial.SerialException as e:
            logger.error(f"Failed to connect to {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from serial port"""
        self.stop_streaming()
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            logger.info("Disconnected from serial port")
    
    def calculate_crc16(self, data: bytes) -> int:
        """Calculate CRC-16 checksum"""
        crc = 0xFFFF
        for byte in data:
            crc ^= byte << 8
            for _ in range(8):
                if crc & 0x8000:
                    crc = (crc << 1) ^ 0x1021
                else:
                    crc <<= 1
                crc &= 0xFFFF
        return crc
    
    def create_packet(self, cmd_type: int, payload: bytes = b'') -> bytes:
        """Create a protocol packet"""
        packet = struct.pack('BBB', self.HEADER_BYTE_1, self.HEADER_BYTE_2, cmd_type)
        packet += struct.pack('B', len(payload))
        packet += payload
        
        # Calculate and append CRC
        crc = self.calculate_crc16(packet)
        packet += struct.pack('<H', crc)
        
        return packet
    
    def parse_command(self, data: bytes) -> Optional[Tuple[int, bytes]]:
        """Parse incoming command packet"""
        if len(data) < 6:  # Minimum packet size
            return None
        
        # Check header
        if data[0] != self.HEADER_BYTE_1 or data[1] != self.HEADER_BYTE_2:
            logger.warning("Invalid packet header")
            return None
        
        cmd_type = data[2]
        payload_length = data[3]
        
        if len(data) < 4 + payload_length + 2:
            logger.warning("Incomplete packet")
            return None
        
        payload = data[4:4+payload_length]
        received_crc = struct.unpack('<H', data[4+payload_length:4+payload_length+2])[0]
        
        # Verify CRC
        calculated_crc = self.calculate_crc16(data[:4+payload_length])
        if received_crc != calculated_crc:
            logger.warning(f"CRC mismatch: received {received_crc:04X}, calculated {calculated_crc:04X}")
            return None
        
        return cmd_type, payload
    
    def generate_vitals_data(self) -> Tuple[int, int, float]:
        """Generate simulated vitals data"""
        # Simulate heart rate with some variation and trends
        time_factor = time.time() / 10  # Slow variation
        hr_noise = random.gauss(0, 2)
        heart_rate = int(self.base_heart_rate + 
                        math.sin(time_factor) * 5 + 
                        hr_noise)
        heart_rate = max(50, min(150, heart_rate))
        
        # Simulate SpO2 with less variation
        spo2_noise = random.gauss(0, 0.5)
        spo2 = int(self.base_spo2 + spo2_noise)
        spo2 = max(90, min(100, spo2))
        
        # Simulate ECG waveform
        ecg_time = time.time() * self.ecg_frequency * 2 * math.pi
        ecg_value = (math.sin(ecg_time) * 0.8 + 
                    math.sin(ecg_time * 2) * 0.2 + 
                    random.gauss(0, 0.05))
        ecg_value = max(-2.0, min(2.0, ecg_value))
        
        return heart_rate, spo2, ecg_value
    
    def create_vitals_packet(self) -> bytes:
        """Create a vitals data packet"""
        heart_rate, spo2, ecg_value = self.generate_vitals_data()
        
        # Create payload
        payload = struct.pack('<H', self.sequence_number)  # Sequence number
        payload += struct.pack('<H', heart_rate)           # Heart rate
        payload += struct.pack('<H', spo2)                 # SpO2
        payload += struct.pack('<f', ecg_value)            # ECG value
        payload += struct.pack('<Q', int(time.time() * 1000000))  # Timestamp (microseconds)
        
        self.sequence_number = (self.sequence_number + 1) % 65536
        
        return self.create_packet(self.RESP_VITALS_DATA, payload)
    
    def create_status_packet(self) -> bytes:
        """Create a device status packet"""
        payload = struct.pack('B', 0x01)  # Device type: vitals monitor
        payload += struct.pack('B', 0x00)  # Status: OK
        payload += struct.pack('<H', self.battery_level)  # Battery level
        payload += struct.pack('<I', int(time.time()))    # Uptime
        payload += self.device_serial.encode('ascii')[:16].ljust(16, b'\x00')  # Serial number
        
        return self.create_packet(self.RESP_DEVICE_STATUS, payload)
    
    def send_ack(self):
        """Send ACK response"""
        if self.serial_conn:
            packet = self.create_packet(self.RESP_ACK)
            self.serial_conn.write(packet)
            logger.debug("Sent ACK")
    
    def send_nak(self):
        """Send NAK response"""
        if self.serial_conn:
            packet = self.create_packet(self.RESP_NAK)
            self.serial_conn.write(packet)
            logger.debug("Sent NAK")
    
    def start_streaming(self, sampling_rate: int = 100):
        """Start vitals data streaming"""
        if self.is_streaming:
            return
        
        self.is_streaming = True
        self.sampling_rate = sampling_rate
        
        def streaming_loop():
            interval = 1.0 / self.sampling_rate
            logger.info(f"Started vitals streaming at {self.sampling_rate} Hz")
            
            while self.is_streaming and self.serial_conn and self.serial_conn.is_open:
                try:
                    packet = self.create_vitals_packet()
                    self.serial_conn.write(packet)
                    time.sleep(interval)
                except Exception as e:
                    logger.error(f"Error in streaming loop: {e}")
                    break
            
            logger.info("Stopped vitals streaming")
        
        self.streaming_thread = threading.Thread(target=streaming_loop, daemon=True)
        self.streaming_thread.start()
    
    def stop_streaming(self):
        """Stop vitals data streaming"""
        self.is_streaming = False
        if self.streaming_thread:
            self.streaming_thread.join(timeout=2.0)
    
    def handle_command(self, cmd_type: int, payload: bytes):
        """Handle incoming command"""
        logger.info(f"Received command: 0x{cmd_type:02X}")
        
        if cmd_type == self.CMD_START_VITALS:
            sampling_rate = 100  # Default
            if len(payload) >= 2:
                sampling_rate = struct.unpack('<H', payload[:2])[0]
            
            self.start_streaming(sampling_rate)
            self.send_ack()
            
        elif cmd_type == self.CMD_STOP_VITALS:
            self.stop_streaming()
            self.send_ack()
            
        elif cmd_type == self.CMD_DEVICE_STATUS:
            status_packet = self.create_status_packet()
            if self.serial_conn:
                self.serial_conn.write(status_packet)
            
        elif cmd_type == self.CMD_CALIBRATE:
            # Simulate calibration delay
            time.sleep(2.0)
            self.send_ack()
            logger.info("Calibration completed")
            
        else:
            logger.warning(f"Unknown command: 0x{cmd_type:02X}")
            self.send_nak()
    
    def run(self):
        """Main simulation loop"""
        if not self.connect():
            return
        
        logger.info("Vitals simulator started. Waiting for commands...")
        
        try:
            buffer = b''
            while True:
                if self.serial_conn.in_waiting > 0:
                    data = self.serial_conn.read(self.serial_conn.in_waiting)
                    buffer += data
                    
                    # Process complete packets
                    while len(buffer) >= 6:
                        # Find packet start
                        start_idx = -1
                        for i in range(len(buffer) - 1):
                            if (buffer[i] == self.HEADER_BYTE_1 and 
                                buffer[i + 1] == self.HEADER_BYTE_2):
                                start_idx = i
                                break
                        
                        if start_idx == -1:
                            buffer = b''
                            break
                        
                        if start_idx > 0:
                            buffer = buffer[start_idx:]
                        
                        if len(buffer) < 4:
                            break
                        
                        payload_length = buffer[3]
                        packet_length = 4 + payload_length + 2
                        
                        if len(buffer) < packet_length:
                            break
                        
                        packet = buffer[:packet_length]
                        buffer = buffer[packet_length:]
                        
                        # Parse and handle command
                        result = self.parse_command(packet)
                        if result:
                            cmd_type, payload = result
                            self.handle_command(cmd_type, payload)
                
                time.sleep(0.001)  # Small delay to prevent busy waiting
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
        finally:
            self.disconnect()

def main():
    parser = argparse.ArgumentParser(description='AyurSutra Vitals Device Simulator')
    parser.add_argument('--port', '-p', required=True, help='Serial port (e.g., COM3 or /dev/ttyUSB0)')
    parser.add_argument('--baudrate', '-b', type=int, default=115200, help='Baud rate (default: 115200)')
    parser.add_argument('--heart-rate', type=int, default=75, help='Base heart rate (default: 75)')
    parser.add_argument('--spo2', type=int, default=98, help='Base SpO2 (default: 98)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    simulator = VitalsSimulator(args.port, args.baudrate)
    simulator.base_heart_rate = args.heart_rate
    simulator.base_spo2 = args.spo2
    
    try:
        simulator.run()
    except Exception as e:
        logger.error(f"Simulator error: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())