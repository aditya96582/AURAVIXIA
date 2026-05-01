# AyurSutra Care - IoT Device Communication Protocol

## Overview

This document defines the USB CDC-ACM communication protocol between AyurSutra Care Android app and connected medical devices (vitals monitor and light therapy device).

## Protocol Specifications

### Physical Layer
- **Interface**: USB CDC-ACM (Communication Device Class - Abstract Control Model)
- **Baud Rate**: 115200 bps
- **Data Bits**: 8
- **Stop Bits**: 1
- **Parity**: None
- **Flow Control**: None

### Frame Format

All communication uses binary frames with the following structure:

```
+--------+--------+--------+--------+--------+...+--------+--------+
| Header | Header |  CMD   | Length |      Payload      |  CRC16  |
|  0xAA  |  0x55  |  Type  |        |                   |         |
+--------+--------+--------+--------+--------+...+--------+--------+
   1B       1B       1B       1B       0-255B           2B
```

### Header
- **Byte 0**: 0xAA (Start marker)
- **Byte 1**: 0x55 (Start marker)

### Command Types

#### Device → App (Data Streaming)
- `0x10`: Vitals Data Packet
- `0x11`: Device Status
- `0x12`: Calibration Data
- `0x13`: Error Report

#### App → Device (Commands)
- `0x01`: Light Control Command
- `0x02`: Device Status Request
- `0x03`: Calibration Command
- `0x04`: Start Vitals Streaming
- `0x05`: Stop Vitals Streaming

#### Responses
- `0x06`: ACK (Acknowledgment)
- `0x15`: NAK (Negative Acknowledgment)
- `0x07`: Data Response

### Payload Formats

#### Vitals Data Packet (0x10)
```
Offset | Size | Field        | Description
-------|------|--------------|----------------------------------
0      | 2    | Sequence     | Packet sequence number (0-65535)
2      | 2    | Heart Rate   | Heart rate in BPM (30-220)
4      | 2    | SpO2         | Oxygen saturation % (70-100)
6      | 4    | ECG Value    | ECG reading as float (-5.0 to 5.0)
10     | 8    | Timestamp    | Unix timestamp in microseconds
18     | 2    | CRC16        | CRC-16 checksum
```

#### Light Control Command (0x01)
```
Offset | Size | Field        | Description
-------|------|--------------|----------------------------------
0      | 2    | Intensity    | Light intensity (0-100%)
2      | 4    | Spectrum     | Light spectrum flags
                              | Bit 0: Red
                              | Bit 1: Green  
                              | Bit 2: Blue
                              | Bit 3: Infrared
6      | 2    | CRC16        | CRC-16 checksum
```

#### Device Status Response (0x11)
```
Offset | Size | Field        | Description
-------|------|--------------|----------------------------------
0      | 1    | Device Type  | 0x01=Vitals, 0x02=Light Therapy
1      | 1    | Status       | 0x00=OK, 0x01=Error, 0x02=Calibrating
2      | 2    | Battery      | Battery level % (0-100)
4      | 4    | Uptime       | Device uptime in seconds
8      | 16   | Serial       | Device serial number (ASCII)
24     | 2    | CRC16        | CRC-16 checksum
```

### CRC-16 Calculation

Uses CRC-16-CCITT (polynomial 0x1021) with initial value 0xFFFF.

```c
uint16_t calculate_crc16(uint8_t *data, uint16_t length) {
    uint16_t crc = 0xFFFF;
    
    for (uint16_t i = 0; i < length; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t j = 0; j < 8; j++) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ 0x1021;
            } else {
                crc <<= 1;
            }
        }
    }
    
    return crc;
}
```

## Communication Flow

### Device Discovery and Connection

1. **USB Device Attachment**
   - Android detects USB device via `UsbManager`
   - App checks device VID/PID against known devices
   - Requests USB permission if needed

2. **Initial Handshake**
   ```
   App → Device: Status Request (0x02)
   Device → App: Device Status (0x11) + ACK (0x06)
   ```

3. **Device Identification**
   - App validates device type and serial number
   - Establishes communication parameters

### Vitals Streaming

1. **Start Streaming**
   ```
   App → Device: Start Vitals Command (0x04) + Sampling Rate
   Device → App: ACK (0x06)
   ```

2. **Data Streaming**
   ```
   Device → App: Vitals Data (0x10) [Continuous at 100Hz]
   ```

3. **Stop Streaming**
   ```
   App → Device: Stop Vitals Command (0x05)
   Device → App: ACK (0x06)
   ```

### Light Therapy Control

1. **Set Light Parameters**
   ```
   App → Device: Light Control (0x01) + Intensity + Spectrum
   Device → App: ACK (0x06)
   ```

2. **Status Monitoring**
   ```
   App → Device: Status Request (0x02) [Every 5 seconds]
   Device → App: Device Status (0x11)
   ```

## Error Handling

### Timeout Handling
- **Command Timeout**: 1000ms for commands
- **Data Timeout**: 500ms for vitals data
- **Retry Logic**: 3 attempts with exponential backoff

### Error Codes
- `0x01`: Invalid command
- `0x02`: Checksum error
- `0x03`: Device busy
- `0x04`: Sensor error
- `0x05`: Calibration required
- `0x06`: Hardware fault

### Recovery Procedures

1. **Communication Error**
   - Send NAK (0x15)
   - Request retransmission
   - Reset connection if persistent

2. **Device Error**
   - Stop current operation
   - Request device status
   - Initiate calibration if needed

3. **Data Integrity**
   - Validate CRC on all packets
   - Discard corrupted data
   - Log error for analysis

## Performance Requirements

### Latency
- **Vitals Data**: < 10ms from sensor to app
- **Command Response**: < 100ms
- **Status Updates**: < 500ms

### Throughput
- **Vitals Streaming**: 100 samples/second
- **Command Rate**: Up to 10 commands/second
- **Data Rate**: ~2KB/second sustained

### Reliability
- **Packet Loss**: < 0.1%
- **Command Success**: > 99.9%
- **Connection Uptime**: > 99.5%

## Security Considerations

### Data Integrity
- CRC-16 validation on all packets
- Sequence number tracking
- Duplicate detection

### Device Authentication
- Serial number validation
- Firmware version checking
- Certificate-based authentication (future)

### Data Privacy
- No sensitive data in protocol headers
- Encrypted storage of device credentials
- Secure disposal of communication buffers

## Testing and Validation

### Unit Tests
- CRC calculation validation
- Packet parsing/generation
- Error handling scenarios

### Integration Tests
- End-to-end communication
- Device simulation
- Performance benchmarking

### Hardware-in-the-Loop Testing
- Real device communication
- Stress testing
- Long-duration reliability

## Implementation Notes

### Android Side
- Use `UsbSerialForAndroid` library
- Implement in dedicated service
- Handle USB permissions properly
- Buffer management for high-frequency data

### Firmware Side
- FreeRTOS task-based architecture
- Interrupt-driven USB handling
- Circular buffers for data streaming
- Watchdog timer for reliability

### Performance Optimization
- Minimize memory allocations
- Use efficient data structures
- Implement flow control
- Optimize for real-time performance

## Version History

| Version | Date       | Changes                           |
|---------|------------|-----------------------------------|
| 1.0     | 2024-01-01 | Initial protocol specification    |
| 1.1     | 2024-01-15 | Added light therapy commands      |
| 1.2     | 2024-02-01 | Enhanced error handling           |

## References

- USB CDC-ACM Specification
- Medical Device Communication Standards
- Real-time System Design Principles
- Android USB Host API Documentation