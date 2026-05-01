package com.medtech.app.ui.vitals

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.medtech.app.usb.UsbService
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class VitalsViewModel @Inject constructor(
    private val usbService: UsbService
) : ViewModel() {
    
    private val _uiState = MutableStateFlow(VitalsUiState())
    val uiState: StateFlow<VitalsUiState> = _uiState.asStateFlow()
    
    private val ecgBuffer = mutableListOf<Float>()
    private val maxEcgPoints = 100
    
    init {
        observeUsbConnection()
        observeVitalsData()
    }
    
    private fun observeUsbConnection() {
        viewModelScope.launch {
            usbService.connectionState.collect { connectionState ->
                _uiState.value = _uiState.value.copy(
                    isConnected = connectionState == UsbService.ConnectionState.CONNECTED,
                    deviceName = if (connectionState == UsbService.ConnectionState.CONNECTED) 
                        "AyurSutra Vitals Monitor" else null,
                    error = if (connectionState == UsbService.ConnectionState.ERROR) 
                        "Device connection error" else null
                )
            }
        }
    }
    
    private fun observeVitalsData() {
        viewModelScope.launch {
            usbService.vitalsData.collect { vitalsData ->
                // Update ECG buffer
                ecgBuffer.add(vitalsData.ecgValue)
                if (ecgBuffer.size > maxEcgPoints) {
                    ecgBuffer.removeAt(0)
                }
                
                _uiState.value = _uiState.value.copy(
                    vitalsData = vitalsData,
                    ecgData = ecgBuffer.toList()
                )
            }
        }
    }
    
    fun toggleConnection() {
        viewModelScope.launch {
            if (_uiState.value.isConnected) {
                usbService.disconnect()
            } else {
                // Connection is handled by MainActivity when USB device is attached
                _uiState.value = _uiState.value.copy(
                    error = "Please connect USB device"
                )
            }
        }
    }
    
    fun clearError() {
        _uiState.value = _uiState.value.copy(error = null)
    }
}

data class VitalsUiState(
    val isConnected: Boolean = false,
    val deviceName: String? = null,
    val vitalsData: UsbService.VitalsData = UsbService.VitalsData(),
    val ecgData: List<Float> = emptyList(),
    val error: String? = null
)