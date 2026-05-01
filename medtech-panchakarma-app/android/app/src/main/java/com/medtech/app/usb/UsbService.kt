package com.medtech.app.usb

import android.app.Service
import android.content.Intent
import android.hardware.usb.UsbDevice
import android.hardware.usb.UsbManager
import android.os.Binder
import android.os.IBinder
import android.util.Log
import com.hoho.android.usbserial.driver.UsbSerialDriver
import com.hoho.android.usbserial.driver.UsbSerialPort
import com.hoho.android.usbserial.driver.UsbSerialProber
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.io.IOException
import javax.inject.Inject

class UsbService : Service() {
    
    private val binder = UsbServiceBinder()
    private var serialPort: UsbSerialPort? = null
    private var serviceScope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    
    private val _connectionState = MutableStateFlow(ConnectionState.DISCONNECTED)
    val connectionState: StateFlow<ConnectionState> = _connectionState
    
    private val _vitalsData = MutableStateFlow(VitalsData())
    val vitalsData: StateFlow<VitalsData> = _vitalsData
    
    private val serialParser = SerialParser()
    
    enum class ConnectionState {
        DISCONNECTED, CONNECTING, CONNECTED, ERROR
    }
    
    data class VitalsData(
        val heartRate: Int = 0,
        val spo2: Int = 0,
        val ecgValue: Float = 0f,
        val timestamp: Long = System.currentTimeMillis()
    )
    
    inner class UsbServiceBinder : Binder() {
        fun getService(): UsbService = this@UsbService
    }
    
    override fun onBind(intent: Intent?): IBinder = binder
    
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val device = intent?.getParcelableExtra<UsbDevice>(UsbManager.EXTRA_DEVICE)
        device?.let { connectToDevice(it) }
        return START_STICKY
    }
    
    private fun connectToDevice(device: UsbDevice) {
        serviceScope.launch {
            try {
                _connectionState.value = ConnectionState.CONNECTING
                
                val manager = getSystemService(USB_SERVICE) as UsbManager
                val availableDrivers = UsbSerialProber.getDefaultProber().findAllDrivers(manager)
                
                if (availableDrivers.isEmpty()) {
                    Log.e(TAG, "No USB drivers found")
                    _connectionState.value = ConnectionState.ERROR
                    return@launch
                }
                
                val driver = availableDrivers[0]
                val connection = manager.openDevice(driver.device)
                
                if (connection == null) {
                    Log.e(TAG, "Failed to open USB connection")
                    _connectionState.value = ConnectionState.ERROR
                    return@launch
                }
                
                serialPort = driver.ports[0].apply {
                    open(connection)
                    setParameters(115200, 8, UsbSerialPort.STOPBITS_1, UsbSerialPort.PARITY_NONE)
                }
                
                _connectionState.value = ConnectionState.CONNECTED
                startDataReading()
                
            } catch (e: Exception) {
                Log.e(TAG, "Error connecting to device", e)
                _connectionState.value = ConnectionState.ERROR
            }
        }
    }
    
    private fun startDataReading() {
        serviceScope.launch {
            val buffer = ByteArray(1024)
            
            while (_connectionState.value == ConnectionState.CONNECTED) {
                try {
                    val bytesRead = serialPort?.read(buffer, 100) ?: 0
                    if (bytesRead > 0) {
                        val data = buffer.copyOf(bytesRead)
                        processReceivedData(data)
                    }
                } catch (e: IOException) {
                    Log.e(TAG, "Error reading from USB", e)
                    _connectionState.value = ConnectionState.ERROR
                    break
                }
                delay(10) // 100Hz sampling rate
            }
        }
    }
    
    private fun processReceivedData(data: ByteArray) {
        val parsedData = serialParser.parseVitalsData(data)
        parsedData?.let {
            _vitalsData.value = it
        }
    }
    
    fun sendLightCommand(intensity: Int, spectrum: String): Boolean {
        return try {
            val command = UsbProtocol.createLightCommand(intensity, spectrum)
            serialPort?.write(command, 1000)
            true
        } catch (e: Exception) {
            Log.e(TAG, "Error sending light command", e)
            false
        }
    }
    
    fun disconnect() {
        serviceScope.launch {
            try {
                serialPort?.close()
                serialPort = null
                _connectionState.value = ConnectionState.DISCONNECTED
            } catch (e: Exception) {
                Log.e(TAG, "Error disconnecting", e)
            }
        }
    }
    
    override fun onDestroy() {
        super.onDestroy()
        disconnect()
        serviceScope.cancel()
    }
    
    companion object {
        private const val TAG = "UsbService"
    }
}