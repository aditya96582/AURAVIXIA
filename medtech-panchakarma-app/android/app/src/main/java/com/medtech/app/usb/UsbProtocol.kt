package com.medtech.app.usb

import java.nio.ByteBuffer
import java.nio.ByteOrder

object UsbProtocol {
    
    // Command types
    const val CMD_LIGHT_CONTROL = 0x01
    const val CMD_DEVICE_STATUS = 0x02
    const val CMD_CALIBRATE = 0x03
    const val CMD_START_VITALS = 0x04
    const val CMD_STOP_VITALS = 0x05
    
    // Response types
    const val RESP_ACK = 0x06
    const val RESP_NAK = 0x15
    const val RESP_DATA = 0x07
    
    // Light therapy spectrums
    const val SPECTRUM_RED = "RED"
    const val SPECTRUM_BLUE = "BLUE"
    const val SPECTRUM_GREEN = "GREEN"
    const val SPECTRUM_WHITE = "WHITE"
    const val SPECTRUM_INFRARED = "IR"
    
    fun createLightCommand(intensity: Int, spectrum: String): ByteArray {
        val buffer = ByteBuffer.allocate(12).order(ByteOrder.LITTLE_ENDIAN)
        
        // Header
        buffer.put(0xAA.toByte())
        buffer.put(0x55.toByte())
        
        // Command type
        buffer.put(CMD_LIGHT_CONTROL.toByte())
        
        // Payload length
        buffer.put(6.toByte())
        
        // Intensity (0-100)
        buffer.putShort(intensity.coerceIn(0, 100).toShort())
        
        // Spectrum (4 bytes)
        val spectrumBytes = when (spectrum) {
            SPECTRUM_RED -> byteArrayOf(0x01, 0x00, 0x00, 0x00)
            SPECTRUM_BLUE -> byteArrayOf(0x00, 0x01, 0x00, 0x00)
            SPECTRUM_GREEN -> byteArrayOf(0x00, 0x00, 0x01, 0x00)
            SPECTRUM_WHITE -> byteArrayOf(0x01, 0x01, 0x01, 0x00)
            SPECTRUM_INFRARED -> byteArrayOf(0x00, 0x00, 0x00, 0x01)
            else -> byteArrayOf(0x01, 0x01, 0x01, 0x00) // Default to white
        }
        buffer.put(spectrumBytes)
        
        // CRC
        val data = buffer.array().sliceArray(0..buffer.position() - 1)
        val crc = calculateCRC(data)
        buffer.putShort(crc.toShort())
        
        return buffer.array()
    }
    
    fun createStatusCommand(): ByteArray {
        val buffer = ByteBuffer.allocate(6).order(ByteOrder.LITTLE_ENDIAN)
        
        buffer.put(0xAA.toByte())
        buffer.put(0x55.toByte())
        buffer.put(CMD_DEVICE_STATUS.toByte())
        buffer.put(0.toByte()) // No payload
        
        val crc = calculateCRC(buffer.array().sliceArray(0..3))
        buffer.putShort(crc.toShort())
        
        return buffer.array()
    }
    
    fun createVitalsStartCommand(): ByteArray {
        val buffer = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN)
        
        buffer.put(0xAA.toByte())
        buffer.put(0x55.toByte())
        buffer.put(CMD_START_VITALS.toByte())
        buffer.put(2.toByte()) // Payload length
        
        // Sampling rate (100 Hz)
        buffer.putShort(100.toShort())
        
        val crc = calculateCRC(buffer.array().sliceArray(0..5))
        buffer.putShort(crc.toShort())
        
        return buffer.array()
    }
    
    fun createVitalsStopCommand(): ByteArray {
        val buffer = ByteBuffer.allocate(6).order(ByteOrder.LITTLE_ENDIAN)
        
        buffer.put(0xAA.toByte())
        buffer.put(0x55.toByte())
        buffer.put(CMD_STOP_VITALS.toByte())
        buffer.put(0.toByte()) // No payload
        
        val crc = calculateCRC(buffer.array().sliceArray(0..3))
        buffer.putShort(crc.toShort())
        
        return buffer.array()
    }
    
    fun parseResponse(data: ByteArray): CommandResponse? {
        if (data.size < 4) return null
        
        val buffer = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
        
        // Check header
        if (buffer.get() != 0xAA.toByte() || buffer.get() != 0x55.toByte()) {
            return null
        }
        
        val responseType = buffer.get().toInt() and 0xFF
        val payloadLength = buffer.get().toInt() and 0xFF
        
        val payload = if (payloadLength > 0) {
            ByteArray(payloadLength).also { buffer.get(it) }
        } else {
            byteArrayOf()
        }
        
        // Verify CRC
        val expectedCrc = buffer.short.toInt() and 0xFFFF
        val calculatedCrc = calculateCRC(data.sliceArray(0..data.size - 3))
        
        if (expectedCrc != calculatedCrc) {
            return null
        }
        
        return CommandResponse(responseType, payload)
    }
    
    private fun calculateCRC(data: ByteArray): Int {
        var crc = 0xFFFF
        
        for (byte in data) {
            crc = crc xor (byte.toInt() and 0xFF)
            for (i in 0 until 8) {
                if (crc and 1 != 0) {
                    crc = (crc shr 1) xor 0xA001
                } else {
                    crc = crc shr 1
                }
            }
        }
        
        return crc and 0xFFFF
    }
    
    data class CommandResponse(
        val type: Int,
        val payload: ByteArray
    ) {
        val isAck: Boolean get() = type == RESP_ACK
        val isNak: Boolean get() = type == RESP_NAK
        val isData: Boolean get() = type == RESP_DATA
    }
}