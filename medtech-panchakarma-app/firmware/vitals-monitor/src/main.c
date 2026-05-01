/**
 * AyurSutra Care - Vitals Monitor Firmware
 * ESP32-S3 based vitals monitoring device
 * Features: Heart Rate, SpO2, ECG monitoring with USB CDC streaming
 */

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_system.h"
#include "esp_log.h"
#include "driver/gpio.h"
#include "driver/adc.h"
#include "esp_adc_cal.h"
#include "tinyusb.h"
#include "tusb_cdc_acm.h"

#include "sensors.h"
#include "usb_cdc.h"
#include "protocol.h"

static const char *TAG = "VITALS_MAIN";

// Task handles
TaskHandle_t sensor_task_handle = NULL;
TaskHandle_t usb_task_handle = NULL;
TaskHandle_t data_processing_task_handle = NULL;

// Data queues
QueueHandle_t sensor_data_queue;
QueueHandle_t usb_tx_queue;

// Device configuration
typedef struct {
    bool vitals_streaming_enabled;
    uint16_t sampling_rate_hz;
    uint8_t device_id;
} device_config_t;

static device_config_t device_config = {
    .vitals_streaming_enabled = false,
    .sampling_rate_hz = 100,
    .device_id = 0x01
};

/**
 * Sensor data acquisition task
 * Samples HR, SpO2, ECG at configured rate
 */
void sensor_task(void *pvParameters) {
    sensor_data_t sensor_data;
    TickType_t last_wake_time = xTaskGetTickCount();
    const TickType_t sampling_period = pdMS_TO_TICKS(1000 / device_config.sampling_rate_hz);
    
    ESP_LOGI(TAG, "Sensor task started, sampling at %d Hz", device_config.sampling_rate_hz);
    
    while (1) {
        if (device_config.vitals_streaming_enabled) {
            // Read sensor values
            sensor_data.heart_rate = read_heart_rate();
            sensor_data.spo2 = read_spo2();
            sensor_data.ecg_value = read_ecg();
            sensor_data.timestamp = esp_timer_get_time();
            sensor_data.sequence_number = get_next_sequence_number();
            
            // Send to data processing queue
            if (xQueueSend(sensor_data_queue, &sensor_data, 0) != pdTRUE) {
                ESP_LOGW(TAG, "Sensor data queue full, dropping sample");
            }
        }
        
        vTaskDelayUntil(&last_wake_time, sampling_period);
    }
}

/**
 * Data processing and protocol formatting task
 */
void data_processing_task(void *pvParameters) {
    sensor_data_t sensor_data;
    protocol_packet_t packet;
    
    ESP_LOGI(TAG, "Data processing task started");
    
    while (1) {
        if (xQueueReceive(sensor_data_queue, &sensor_data, portMAX_DELAY) == pdTRUE) {
            // Create protocol packet
            if (create_vitals_packet(&sensor_data, &packet) == ESP_OK) {
                // Send to USB transmission queue
                if (xQueueSend(usb_tx_queue, &packet, pdMS_TO_TICKS(10)) != pdTRUE) {
                    ESP_LOGW(TAG, "USB TX queue full, dropping packet");
                }
            }
        }
    }
}

/**
 * USB communication task
 */
void usb_task(void *pvParameters) {
    protocol_packet_t tx_packet;
    uint8_t rx_buffer[256];
    size_t rx_size;
    
    ESP_LOGI(TAG, "USB task started");
    
    while (1) {
        // Handle incoming USB data (commands)
        if (tinyusb_cdcacm_read(TINYUSB_CDC_ACM_0, rx_buffer, sizeof(rx_buffer), &rx_size) == ESP_OK) {
            if (rx_size > 0) {
                handle_usb_command(rx_buffer, rx_size);
            }
        }
        
        // Handle outgoing USB data (vitals packets)
        if (xQueueReceive(usb_tx_queue, &tx_packet, pdMS_TO_TICKS(1)) == pdTRUE) {
            if (tinyusb_cdcacm_write_queue(TINYUSB_CDC_ACM_0, tx_packet.data, tx_packet.length) != ESP_OK) {
                ESP_LOGW(TAG, "Failed to queue USB data for transmission");
            }
        }
        
        // Flush USB TX buffer
        tinyusb_cdcacm_write_flush(TINYUSB_CDC_ACM_0, 0);
        
        vTaskDelay(pdMS_TO_TICKS(1)); // 1ms delay for USB processing
    }
}

/**
 * Handle incoming USB commands
 */
void handle_usb_command(uint8_t *data, size_t length) {
    command_packet_t cmd;
    response_packet_t response;
    
    if (parse_command_packet(data, length, &cmd) != ESP_OK) {
        ESP_LOGW(TAG, "Invalid command packet received");
        send_nak_response();
        return;
    }
    
    ESP_LOGI(TAG, "Received command: 0x%02X", cmd.command_type);
    
    switch (cmd.command_type) {
        case CMD_START_VITALS:
            device_config.vitals_streaming_enabled = true;
            if (cmd.payload_length >= 2) {
                device_config.sampling_rate_hz = (cmd.payload[1] << 8) | cmd.payload[0];
            }
            ESP_LOGI(TAG, "Vitals streaming started at %d Hz", device_config.sampling_rate_hz);
            send_ack_response();
            break;
            
        case CMD_STOP_VITALS:
            device_config.vitals_streaming_enabled = false;
            ESP_LOGI(TAG, "Vitals streaming stopped");
            send_ack_response();
            break;
            
        case CMD_DEVICE_STATUS:
            send_status_response();
            break;
            
        case CMD_CALIBRATE:
            if (calibrate_sensors() == ESP_OK) {
                send_ack_response();
            } else {
                send_nak_response();
            }
            break;
            
        default:
            ESP_LOGW(TAG, "Unknown command: 0x%02X", cmd.command_type);
            send_nak_response();
            break;
    }
}

/**
 * Initialize device and start tasks
 */
void app_main(void) {
    ESP_LOGI(TAG, "AyurSutra Vitals Monitor starting...");
    
    // Initialize hardware
    ESP_ERROR_CHECK(init_sensors());
    ESP_ERROR_CHECK(init_usb_cdc());
    
    // Create queues
    sensor_data_queue = xQueueCreate(10, sizeof(sensor_data_t));
    usb_tx_queue = xQueueCreate(20, sizeof(protocol_packet_t));
    
    if (sensor_data_queue == NULL || usb_tx_queue == NULL) {
        ESP_LOGE(TAG, "Failed to create queues");
        return;
    }
    
    // Create tasks
    xTaskCreate(sensor_task, "sensor_task", 4096, NULL, 5, &sensor_task_handle);
    xTaskCreate(data_processing_task, "data_proc_task", 4096, NULL, 4, &data_processing_task_handle);
    xTaskCreate(usb_task, "usb_task", 4096, NULL, 6, &usb_task_handle);
    
    ESP_LOGI(TAG, "All tasks created successfully");
    ESP_LOGI(TAG, "Device ready for USB connection");
    
    // Main loop - monitor system health
    while (1) {
        // Check task health
        if (eTaskGetState(sensor_task_handle) == eDeleted ||
            eTaskGetState(usb_task_handle) == eDeleted ||
            eTaskGetState(data_processing_task_handle) == eDeleted) {
            ESP_LOGE(TAG, "Critical task failure detected, restarting...");
            esp_restart();
        }
        
        vTaskDelay(pdMS_TO_TICKS(5000)); // Check every 5 seconds
    }
}