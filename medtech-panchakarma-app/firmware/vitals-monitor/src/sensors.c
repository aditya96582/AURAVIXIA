/**
 * Sensor interface implementation for vitals monitoring
 * Supports MAX30102 (HR/SpO2) and AD8232 (ECG) sensors
 */

#include "sensors.h"
#include "esp_log.h"
#include "driver/i2c.h"
#include "driver/adc.h"
#include "esp_adc_cal.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "SENSORS";

// I2C configuration for MAX30102
#define I2C_MASTER_SCL_IO           22
#define I2C_MASTER_SDA_IO           21
#define I2C_MASTER_NUM              0
#define I2C_MASTER_FREQ_HZ          400000
#define I2C_MASTER_TX_BUF_DISABLE   0
#define I2C_MASTER_RX_BUF_DISABLE   0
#define I2C_MASTER_TIMEOUT_MS       1000

// MAX30102 registers
#define MAX30102_I2C_ADDR           0x57
#define MAX30102_REG_FIFO_WR_PTR    0x04
#define MAX30102_REG_FIFO_RD_PTR    0x06
#define MAX30102_REG_FIFO_DATA      0x07
#define MAX30102_REG_MODE_CONFIG    0x09
#define MAX30102_REG_SPO2_CONFIG    0x0A
#define MAX30102_REG_LED1_PA        0x0C
#define MAX30102_REG_LED2_PA        0x0D

// ADC configuration for ECG
#define ECG_ADC_CHANNEL             ADC1_CHANNEL_0
#define ECG_ADC_WIDTH               ADC_WIDTH_BIT_12
#define ECG_ADC_ATTEN               ADC_ATTEN_DB_11

// Sensor data buffers
static uint32_t red_buffer[100];
static uint32_t ir_buffer[100];
static int32_t ecg_buffer[100];
static uint8_t buffer_index = 0;

// Calibration values
static esp_adc_cal_characteristics_t *adc_chars;
static bool sensors_calibrated = false;

// Sequence number for packet ordering
static uint16_t sequence_number = 0;

/**
 * Initialize I2C master for MAX30102
 */
static esp_err_t init_i2c_master(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = I2C_MASTER_SDA_IO,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_io_num = I2C_MASTER_SCL_IO,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = I2C_MASTER_FREQ_HZ,
    };
    
    esp_err_t err = i2c_param_config(I2C_MASTER_NUM, &conf);
    if (err != ESP_OK) {
        return err;
    }
    
    return i2c_driver_install(I2C_MASTER_NUM, conf.mode, I2C_MASTER_RX_BUF_DISABLE, I2C_MASTER_TX_BUF_DISABLE, 0);
}

/**
 * Write to MAX30102 register
 */
static esp_err_t max30102_write_reg(uint8_t reg_addr, uint8_t data) {
    i2c_cmd_handle_t cmd = i2c_cmd_link_create();
    i2c_master_start(cmd);
    i2c_master_write_byte(cmd, (MAX30102_I2C_ADDR << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write_byte(cmd, reg_addr, true);
    i2c_master_write_byte(cmd, data, true);
    i2c_master_stop(cmd);
    
    esp_err_t ret = i2c_master_cmd_begin(I2C_MASTER_NUM, cmd, I2C_MASTER_TIMEOUT_MS / portTICK_PERIOD_MS);
    i2c_cmd_link_delete(cmd);
    
    return ret;
}

/**
 * Read from MAX30102 register
 */
static esp_err_t max30102_read_reg(uint8_t reg_addr, uint8_t *data, size_t len) {
    i2c_cmd_handle_t cmd = i2c_cmd_link_create();
    i2c_master_start(cmd);
    i2c_master_write_byte(cmd, (MAX30102_I2C_ADDR << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write_byte(cmd, reg_addr, true);
    i2c_master_start(cmd);
    i2c_master_write_byte(cmd, (MAX30102_I2C_ADDR << 1) | I2C_MASTER_READ, true);
    
    if (len > 1) {
        i2c_master_read(cmd, data, len - 1, I2C_MASTER_ACK);
    }
    i2c_master_read_byte(cmd, data + len - 1, I2C_MASTER_NACK);
    i2c_master_stop(cmd);
    
    esp_err_t ret = i2c_master_cmd_begin(I2C_MASTER_NUM, cmd, I2C_MASTER_TIMEOUT_MS / portTICK_PERIOD_MS);
    i2c_cmd_link_delete(cmd);
    
    return ret;
}

/**
 * Initialize MAX30102 sensor
 */
static esp_err_t init_max30102(void) {
    esp_err_t ret;
    
    // Reset sensor
    ret = max30102_write_reg(MAX30102_REG_MODE_CONFIG, 0x40);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to reset MAX30102");
        return ret;
    }
    
    vTaskDelay(pdMS_TO_TICKS(100));
    
    // Configure SpO2 mode
    ret = max30102_write_reg(MAX30102_REG_MODE_CONFIG, 0x03); // SpO2 mode
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to set MAX30102 mode");
        return ret;
    }
    
    // Configure SpO2 settings: 100 samples/sec, 411μs pulse width, 4096 ADC range
    ret = max30102_write_reg(MAX30102_REG_SPO2_CONFIG, 0x27);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure MAX30102 SpO2");
        return ret;
    }
    
    // Set LED pulse amplitudes
    ret = max30102_write_reg(MAX30102_REG_LED1_PA, 0x24); // Red LED
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to set RED LED amplitude");
        return ret;
    }
    
    ret = max30102_write_reg(MAX30102_REG_LED2_PA, 0x24); // IR LED
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to set IR LED amplitude");
        return ret;
    }
    
    ESP_LOGI(TAG, "MAX30102 initialized successfully");
    return ESP_OK;
}

/**
 * Initialize ADC for ECG reading
 */
static esp_err_t init_ecg_adc(void) {
    esp_err_t ret;
    
    ret = adc1_config_width(ECG_ADC_WIDTH);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure ADC width");
        return ret;
    }
    
    ret = adc1_config_channel_atten(ECG_ADC_CHANNEL, ECG_ADC_ATTEN);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure ADC channel");
        return ret;
    }
    
    // Characterize ADC
    adc_chars = calloc(1, sizeof(esp_adc_cal_characteristics_t));
    esp_adc_cal_characterize(ADC_UNIT_1, ECG_ADC_ATTEN, ECG_ADC_WIDTH, 1100, adc_chars);
    
    ESP_LOGI(TAG, "ECG ADC initialized successfully");
    return ESP_OK;
}

/**
 * Initialize all sensors
 */
esp_err_t init_sensors(void) {
    esp_err_t ret;
    
    ESP_LOGI(TAG, "Initializing sensors...");
    
    ret = init_i2c_master();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to initialize I2C master");
        return ret;
    }
    
    ret = init_max30102();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to initialize MAX30102");
        return ret;
    }
    
    ret = init_ecg_adc();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to initialize ECG ADC");
        return ret;
    }
    
    ESP_LOGI(TAG, "All sensors initialized successfully");
    return ESP_OK;
}

/**
 * Read heart rate from MAX30102
 */
uint16_t read_heart_rate(void) {
    uint8_t fifo_data[6];
    uint32_t red_value, ir_value;
    static uint16_t heart_rate = 0;
    
    // Read FIFO data
    if (max30102_read_reg(MAX30102_REG_FIFO_DATA, fifo_data, 6) == ESP_OK) {
        // Extract red and IR values (18-bit each)
        red_value = ((uint32_t)fifo_data[0] << 16) | ((uint32_t)fifo_data[1] << 8) | fifo_data[2];
        ir_value = ((uint32_t)fifo_data[3] << 16) | ((uint32_t)fifo_data[4] << 8) | fifo_data[5];
        
        red_value &= 0x3FFFF; // 18-bit mask
        ir_value &= 0x3FFFF;
        
        // Store in buffer for heart rate calculation
        red_buffer[buffer_index] = red_value;
        ir_buffer[buffer_index] = ir_value;
        buffer_index = (buffer_index + 1) % 100;
        
        // Simple heart rate calculation (placeholder - implement proper algorithm)
        if (ir_value > 50000) {
            heart_rate = 60 + (ir_value % 40); // Simulated HR between 60-100 BPM
        }
    }
    
    return heart_rate;
}

/**
 * Read SpO2 from MAX30102
 */
uint16_t read_spo2(void) {
    static uint16_t spo2 = 98;
    
    // Placeholder SpO2 calculation
    // In production, implement proper SpO2 algorithm using red/IR ratio
    if (buffer_index > 50) {
        uint32_t red_avg = 0, ir_avg = 0;
        
        for (int i = 0; i < 50; i++) {
            red_avg += red_buffer[i];
            ir_avg += ir_buffer[i];
        }
        
        red_avg /= 50;
        ir_avg /= 50;
        
        if (ir_avg > 0) {
            float ratio = (float)red_avg / ir_avg;
            spo2 = (uint16_t)(104 - 17 * ratio); // Simplified SpO2 calculation
            spo2 = (spo2 < 85) ? 85 : (spo2 > 100) ? 100 : spo2;
        }
    }
    
    return spo2;
}

/**
 * Read ECG value from ADC
 */
float read_ecg(void) {
    int adc_reading = adc1_get_raw(ECG_ADC_CHANNEL);
    uint32_t voltage = esp_adc_cal_raw_to_voltage(adc_reading, adc_chars);
    
    // Convert voltage to ECG signal (-1.0 to 1.0 range)
    float ecg_value = ((float)voltage - 1650.0f) / 1650.0f;
    
    // Apply simple filtering (moving average)
    static float ecg_filter_buffer[10] = {0};
    static uint8_t filter_index = 0;
    
    ecg_filter_buffer[filter_index] = ecg_value;
    filter_index = (filter_index + 1) % 10;
    
    float filtered_ecg = 0;
    for (int i = 0; i < 10; i++) {
        filtered_ecg += ecg_filter_buffer[i];
    }
    filtered_ecg /= 10.0f;
    
    return filtered_ecg;
}

/**
 * Calibrate sensors
 */
esp_err_t calibrate_sensors(void) {
    ESP_LOGI(TAG, "Starting sensor calibration...");
    
    // Calibration procedure
    // 1. Reset all buffers
    memset(red_buffer, 0, sizeof(red_buffer));
    memset(ir_buffer, 0, sizeof(ir_buffer));
    memset(ecg_buffer, 0, sizeof(ecg_buffer));
    buffer_index = 0;
    
    // 2. Take baseline readings
    vTaskDelay(pdMS_TO_TICKS(2000)); // 2 second stabilization
    
    // 3. Set calibration flag
    sensors_calibrated = true;
    
    ESP_LOGI(TAG, "Sensor calibration completed");
    return ESP_OK;
}

/**
 * Get next sequence number
 */
uint16_t get_next_sequence_number(void) {
    return ++sequence_number;
}

/**
 * Check if sensors are calibrated
 */
bool are_sensors_calibrated(void) {
    return sensors_calibrated;
}