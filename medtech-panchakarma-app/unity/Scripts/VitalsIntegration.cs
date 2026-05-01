using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;
using Newtonsoft.Json;

namespace AyurSutra.Unity
{
    /// <summary>
    /// Integrates Unity AR/VR scenes with real-time vitals monitoring
    /// Automatically adjusts therapy intensity based on user's physiological response
    /// </summary>
    public class VitalsIntegration : MonoBehaviour
    {
        [Header("Vitals Configuration")]
        [SerializeField] private string websocketUrl = "ws://localhost:3000/vitals";
        [SerializeField] private float vitalsCheckInterval = 1.0f;
        [SerializeField] private bool enableAutoIntensityAdjustment = true;
        
        [Header("Threshold Settings")]
        [SerializeField] private int maxHeartRate = 120;
        [SerializeField] private int minSpO2 = 95;
        [SerializeField] private float maxStressLevel = 0.7f;
        
        [Header("Therapy Controls")]
        [SerializeField] private TherapyController therapyController;
        [SerializeField] private PhobiaExposureController phobiaController;
        [SerializeField] private MeditationController meditationController;
        
        // Events
        public static event Action<VitalsData> OnVitalsReceived;
        public static event Action<string> OnAnomalyDetected;
        public static event Action<float> OnIntensityAdjusted;
        
        // Private fields
        private WebSocketConnection websocket;
        private VitalsData currentVitals;
        private float currentStressLevel;
        private bool isMonitoring;
        private Queue<VitalsData> vitalsHistory;
        private const int maxHistorySize = 60; // 1 minute of data at 1Hz
        
        [Serializable]
        public class VitalsData
        {
            public string userId;
            public int heartRate;
            public int spo2;
            public float ecgValue;
            public long timestamp;
            public float stressLevel;
        }
        
        [Serializable]
        public class AnomalyAlert
        {
            public string alertType;
            public string severity;
            public string message;
            public float confidence;
            public List<string> recommendations;
        }
        
        void Start()
        {
            InitializeVitalsIntegration();
        }
        
        void InitializeVitalsIntegration()
        {
            vitalsHistory = new Queue<VitalsData>();
            
            // Initialize WebSocket connection
            websocket = new WebSocketConnection(websocketUrl);
            websocket.OnMessage += HandleVitalsMessage;
            websocket.OnError += HandleWebSocketError;
            
            // Find therapy controllers if not assigned
            if (therapyController == null)
                therapyController = FindObjectOfType<TherapyController>();
            if (phobiaController == null)
                phobiaController = FindObjectOfType<PhobiaExposureController>();
            if (meditationController == null)
                meditationController = FindObjectOfType<MeditationController>();
            
            StartVitalsMonitoring();
        }
        
        public void StartVitalsMonitoring()
        {
            if (!isMonitoring)
            {
                isMonitoring = true;
                websocket.Connect();
                StartCoroutine(VitalsMonitoringLoop());
                Debug.Log("Vitals monitoring started");
            }
        }
        
        public void StopVitalsMonitoring()
        {
            if (isMonitoring)
            {
                isMonitoring = false;
                websocket.Disconnect();
                Debug.Log("Vitals monitoring stopped");
            }
        }
        
        IEnumerator VitalsMonitoringLoop()
        {
            while (isMonitoring)
            {
                yield return new WaitForSeconds(vitalsCheckInterval);
                
                if (currentVitals != null)
                {
                    ProcessVitalsData(currentVitals);
                }
            }
        }
        
        void HandleVitalsMessage(string message)
        {
            try
            {
                var vitalsData = JsonConvert.DeserializeObject<VitalsData>(message);
                currentVitals = vitalsData;
                
                // Add to history
                vitalsHistory.Enqueue(vitalsData);
                if (vitalsHistory.Count > maxHistorySize)
                {
                    vitalsHistory.Dequeue();
                }
                
                // Trigger event
                OnVitalsReceived?.Invoke(vitalsData);
            }
            catch (Exception e)
            {
                Debug.LogError($"Error parsing vitals data: {e.Message}");
            }
        }
        
        void ProcessVitalsData(VitalsData vitals)
        {
            // Calculate stress level based on vitals
            currentStressLevel = CalculateStressLevel(vitals);
            
            // Check for anomalies
            CheckForAnomalies(vitals);
            
            // Auto-adjust therapy intensity if enabled
            if (enableAutoIntensityAdjustment)
            {
                AdjustTherapyIntensity(vitals);
            }
        }
        
        float CalculateStressLevel(VitalsData vitals)
        {
            float stressLevel = 0f;
            
            // Heart rate contribution (normalized)
            float hrStress = Mathf.Clamp01((vitals.heartRate - 70f) / 50f);
            stressLevel += hrStress * 0.4f;
            
            // SpO2 contribution (inverted - lower SpO2 = higher stress)
            float spo2Stress = Mathf.Clamp01((100f - vitals.spo2) / 10f);
            stressLevel += spo2Stress * 0.3f;
            
            // ECG variability contribution
            float ecgStress = Mathf.Clamp01(Mathf.Abs(vitals.ecgValue) / 2f);
            stressLevel += ecgStress * 0.3f;
            
            return Mathf.Clamp01(stressLevel);
        }
        
        void CheckForAnomalies(VitalsData vitals)
        {
            List<string> anomalies = new List<string>();
            
            // Heart rate anomalies
            if (vitals.heartRate > maxHeartRate)
            {
                anomalies.Add($"High heart rate: {vitals.heartRate} BPM");
            }
            else if (vitals.heartRate < 50)
            {
                anomalies.Add($"Low heart rate: {vitals.heartRate} BPM");
            }
            
            // SpO2 anomalies
            if (vitals.spo2 < minSpO2)
            {
                anomalies.Add($"Low oxygen saturation: {vitals.spo2}%");
            }
            
            // Stress level anomalies
            if (currentStressLevel > maxStressLevel)
            {
                anomalies.Add($"High stress level detected: {currentStressLevel:F2}");
            }
            
            // Trigger anomaly events
            foreach (string anomaly in anomalies)
            {
                OnAnomalyDetected?.Invoke(anomaly);
                Debug.LogWarning($"Vitals anomaly detected: {anomaly}");
            }
        }
        
        void AdjustTherapyIntensity(VitalsData vitals)
        {
            float targetIntensity = CalculateTargetIntensity(vitals);
            
            // Apply intensity adjustments to active therapy controllers
            if (therapyController != null && therapyController.IsActive)
            {
                therapyController.SetIntensity(targetIntensity);
            }
            
            if (phobiaController != null && phobiaController.IsActive)
            {
                phobiaController.AdjustExposureIntensity(targetIntensity);
            }
            
            if (meditationController != null && meditationController.IsActive)
            {
                meditationController.SetRelaxationLevel(1f - targetIntensity);
            }
            
            OnIntensityAdjusted?.Invoke(targetIntensity);
        }
        
        float CalculateTargetIntensity(VitalsData vitals)
        {
            // Base intensity calculation
            float baseIntensity = 0.5f;
            
            // Adjust based on heart rate
            if (vitals.heartRate > 100)
            {
                baseIntensity -= (vitals.heartRate - 100) / 100f;
            }
            else if (vitals.heartRate < 70)
            {
                baseIntensity += (70 - vitals.heartRate) / 50f;
            }
            
            // Adjust based on stress level
            baseIntensity -= currentStressLevel * 0.3f;
            
            // Adjust based on SpO2
            if (vitals.spo2 < 98)
            {
                baseIntensity -= (98 - vitals.spo2) / 20f;
            }
            
            return Mathf.Clamp01(baseIntensity);
        }
        
        public VitalsData GetCurrentVitals()
        {
            return currentVitals;
        }
        
        public float GetCurrentStressLevel()
        {
            return currentStressLevel;
        }
        
        public VitalsData[] GetVitalsHistory()
        {
            return vitalsHistory.ToArray();
        }
        
        public void SetThresholds(int maxHR, int minSpO2, float maxStress)
        {
            maxHeartRate = maxHR;
            this.minSpO2 = minSpO2;
            maxStressLevel = maxStress;
            
            Debug.Log($"Vitals thresholds updated: HR<{maxHR}, SpO2>{minSpO2}, Stress<{maxStress}");
        }
        
        void HandleWebSocketError(string error)
        {
            Debug.LogError($"WebSocket error: {error}");
            
            // Attempt reconnection after delay
            StartCoroutine(ReconnectAfterDelay(5f));
        }
        
        IEnumerator ReconnectAfterDelay(float delay)
        {
            yield return new WaitForSeconds(delay);
            
            if (isMonitoring && !websocket.IsConnected)
            {
                Debug.Log("Attempting to reconnect to vitals service...");
                websocket.Connect();
            }
        }
        
        void OnDestroy()
        {
            StopVitalsMonitoring();
            websocket?.Dispose();
        }
        
        void OnApplicationPause(bool pauseStatus)
        {
            if (pauseStatus)
            {
                StopVitalsMonitoring();
            }
            else
            {
                StartVitalsMonitoring();
            }
        }
        
        // Public API for external scripts
        public void EmergencyStop()
        {
            Debug.LogWarning("Emergency stop triggered by vitals monitoring");
            
            // Stop all active therapies
            if (therapyController != null)
                therapyController.EmergencyStop();
            if (phobiaController != null)
                phobiaController.EmergencyStop();
            if (meditationController != null)
                meditationController.EmergencyStop();
            
            // Show emergency UI
            var emergencyUI = FindObjectOfType<EmergencyUI>();
            if (emergencyUI != null)
            {
                emergencyUI.ShowEmergencyAlert("Therapy stopped due to vitals anomaly");
            }
        }
        
        public void SetManualIntensity(float intensity)
        {
            enableAutoIntensityAdjustment = false;
            
            if (therapyController != null)
                therapyController.SetIntensity(intensity);
            if (phobiaController != null)
                phobiaController.AdjustExposureIntensity(intensity);
            if (meditationController != null)
                meditationController.SetRelaxationLevel(1f - intensity);
        }
        
        public void EnableAutoAdjustment(bool enable)
        {
            enableAutoIntensityAdjustment = enable;
            Debug.Log($"Auto intensity adjustment: {(enable ? "Enabled" : "Disabled")}");
        }
    }
}