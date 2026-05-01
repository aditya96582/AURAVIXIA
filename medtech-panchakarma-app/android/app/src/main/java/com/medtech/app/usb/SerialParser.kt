package com.medtech.app.usb

import android.util.Log
import java.nio.ByteBuffer
import java.nio.ByteOrder

class SerialParser {
    
    private val buffer = mutableListOf<Byte>()
    private var sequenceNumber = 0
    
    fun parseVitalsData(data: ByteArray): UsbService.VitalsData? {
        buffer.addAll(data.toList())
        
        while (buffer.size >= PACKET_SIZE) {
            val packet = buffer.take(PACKET_SIZE).toByteArray()
            buffer.removeAll(packet.toList())
            
            if (isValidPacket(packet)) {
                return parsePacket(packet)
            }
        }
        
        return null
    }
    
    private fun isValidPacket(packet: ByteArray): Boolean {
        if (packet.size < PACKET_SIZE) return false
        
        // Check header
        if (packet[0] != HEADER_BYTE_1 || packet[1] != HEADER_BYTE_2) {
            return false
        }
        
        // Check CRC
        val calculatedCrc = calculateCRC(packet.sliceArray(0..packet.size - 3))
        val receivedCrc = ByteBuffer.wrap(packet.sliceArray(packet.size - 2..packet.size - 1))
            .order(ByteOrder.LITTLE_ENDIAN)
            .short
            .toInt() and 0xFFFF
            
        return calculatedCrc == receivedCrc
    }
    
    private fun parsePacket(packet: ByteArray): UsbService.VitalsData {
        val buffer = ByteBuffer.wrap(packet).order(ByteOrder.LITTLE_ENDIAN)
        
        buffer.position(2) // Skip header
        
        val sequence = buffer.short.toInt() and 0xFFFF
        val heartRate = buffer.short.toInt() and 0xFFFF
        val spo2 = buffer.short.toInt() and 0xFFFF
        val ecgValue = buffer.float
        val timestamp = buffer.long
        
        sequenceNumber = sequence
        
        return UsbService.VitalsData(
            heartRate = heartRate,
            spo2 = spo2,
            ecgValue = ecgValue,
            timestamp = timestamp
        )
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
    
    companion object {
        private const val TAG = "SerialParser"
        private const val HEADER_BYTE_1: Byte = 0xAA.toByte()
        private const val HEADER_BYTE_2: Byte = 0x55.toByte()
        private const val PACKET_SIZE = 20 // 2 header + 2 seq + 2 hr + 2 spo2 + 4 ecg + 8 timestamp + 2 crc
    }
}