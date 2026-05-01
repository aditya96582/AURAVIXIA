using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.ARCore;

namespace AyurSutra.Unity
{
    /// <summary>
    /// Controls phobia exposure therapy scenes with adaptive intensity
    /// Monitors user vitals and adjusts exposure level accordingly
    /// </summary>
    public class PhobiaExposureController : MonoBehaviour
    {
        [Header("Exposure Settings")]
        [SerializeField] private PhobiaType phobiaType = PhobiaType.Heights;
        [SerializeField] private float baseIntensity = 0.5f;
        [SerializeField] private float maxIntensity = 1.0f;
        [SerializeField] private float intensityChangeRate = 0.1f;
        [SerializeField] private bool enableGradualExposure = true;
        
        [Header("Scene Objects")]
        [SerializeField] private GameObject[] exposureObjects;
        [SerializeField] private AudioSource[] exposureAudioSources;
        [SerializeField] private ParticleSystem[] exposureEffects;
        [SerializeField] private Light[] sceneLights;
        
        [Header("AR Configuration")]
        [SerializeField] private ARCamera arCamera;
        [SerializeField] private ARPlaneManager planeManager;
        [SerializeField] private ARAnchorManager anchorManager;
        
        [Header("Safety Settings")]
        [SerializeField] private float maxHeartRateThreshold = 130f;
        [SerializeField] private float minSpO2Threshold = 93f;
        [SerializeField] private float maxStressThreshold = 0.8f;
        [SerializeField] private float emergencyStopDelay = 2f;
        
        // Events
        public static event Action<float> OnIntensityChanged;
        public static event Action<PhobiaType> OnExposureStarted;
        public static event Action OnExposureStopped;
        public static event Action OnEmergencyStop;
        
        // Private fields
        private float currentIntensity;
        private bool isActive;
        private bool isEmergencyStopped;
        private VitalsIntegration vitalsIntegration;
        private Coroutine exposureCoroutine;
        private Coroutine safetyMonitorCoroutine;
        
        public enum PhobiaType
        {
            Heights,
            Spiders,
            PublicSpeaking,
            Claustrophobia,
            Flying,
            Darkness,
            Water,
            Crowds
        }
        
        [Serializable]
        public class ExposureLevel
        {
            public string name;
            public float intensityThreshold;
            public GameObject[] objectsToActivate;
            public AudioClip[] audioClips;
            public float lightIntensity;
            public Color lightColor;
            public float particleEmissionRate;
        }
        
        [SerializeField] private ExposureLevel[] exposureLevels;
        
        public bool IsActive => isActive;
        public float CurrentIntensity => currentIntensity;
        public PhobiaType CurrentPhobiaType => phobiaType;
        
        void Start()
        {
            InitializeExposureController();
        }
        
        void InitializeExposureController()
        {
            // Find vitals integration component
            vitalsIntegration = FindObjectOfType<VitalsIntegration>();
            if (vitalsIntegration == null)
            {
                Debug.LogWarning("VitalsIntegration not found. Exposure will run without vitals monitoring.");
            }
            
            // Initialize AR components
            if (arCamera == null)
                arCamera = FindObjectOfType<ARCamera>();
            if (planeManager == null)
                planeManager = FindObjectOfType<ARPlaneManager>();
            if (anchorManager == null)
                anchorManager = FindObjectOfType<ARAnchorManager>();
            
            // Set initial intensity
            currentIntensity = baseIntensity;
            
            // Subscribe to vitals events
            if (vitalsIntegration != null)
            {
                VitalsIntegration.OnVitalsReceived += HandleVitalsUpdate;
                VitalsIntegration.OnAnomalyDetected += HandleVitalsAnomaly;
            }
            
            // Initialize exposure objects (disabled by default)
            SetExposureObjectsActive(false);
        }
        
        public void StartExposure()
        {
            if (isActive || isEmergencyStopped)
                return;
            
            Debug.Log($"Starting {phobiaType} exposure therapy");
            
            isActive = true;
            currentIntensity = baseIntensity;
            
            // Start exposure coroutine
            exposureCoroutine = StartCoroutine(ExposureSequence());
            
            // Start safety monitoring
            if (vitalsIntegration != null)
            {
                safetyMonitorCoroutine = StartCoroutine(SafetyMonitoring());
            }
            
            OnExposureStarted?.Invoke(phobiaType);
        }
        
        public void StopExposure()
        {
            if (!isActive)
                return;
            
            Debug.Log("Stopping exposure therapy");
            
            isActive = false;
            
            // Stop coroutines
            if (exposureCoroutine != null)
            {
                StopCoroutine(exposureCoroutine);
                exposureCoroutine = null;
            }
            
            if (safetyMonitorCoroutine != null)
            {
                StopCoroutine(safetyMonitorCoroutine);
                safetyMonitorCoroutine = null;
            }
            
            // Fade out exposure
            StartCoroutine(FadeOutExposure());
            
            OnExposureStopped?.Invoke();
        }
        
        public void EmergencyStop()
        {
            Debug.LogWarning("Emergency stop activated for phobia exposure");
            
            isEmergencyStopped = true;
            StopExposure();
            
            // Immediate shutdown of all exposure elements
            SetExposureObjectsActive(false);
            StopAllAudio();
            StopAllEffects();
            
            OnEmergencyStop?.Invoke();
            
            // Show emergency message
            StartCoroutine(ShowEmergencyMessage());
        }
        
        IEnumerator ExposureSequence()
        {
            while (isActive && !isEmergencyStopped)
            {
                // Update exposure based on current intensity
                UpdateExposureLevel(currentIntensity);
                
                // Gradual intensity increase if enabled
                if (enableGradualExposure && currentIntensity < maxIntensity)
                {
                    float targetIntensity = Mathf.Min(maxIntensity, currentIntensity + intensityChangeRate * Time.deltaTime);
                    AdjustExposureIntensity(targetIntensity);
                }
                
                yield return null;
            }
        }
        
        IEnumerator SafetyMonitoring()
        {
            while (isActive && vitalsIntegration != null)
            {
                var vitals = vitalsIntegration.GetCurrentVitals();
                if (vitals != null)
                {
                    // Check safety thresholds
                    bool safetyViolation = false;
                    
                    if (vitals.heartRate > maxHeartRateThreshold)
                    {
                        Debug.LogWarning($"Heart rate too high: {vitals.heartRate} BPM");
                        safetyViolation = true;
                    }
                    
                    if (vitals.spo2 < minSpO2Threshold)
                    {
                        Debug.LogWarning($"SpO2 too low: {vitals.spo2}%");
                        safetyViolation = true;
                    }
                    
                    float stressLevel = vitalsIntegration.GetCurrentStressLevel();
                    if (stressLevel > maxStressThreshold)
                    {
                        Debug.LogWarning($"Stress level too high: {stressLevel:F2}");
                        safetyViolation = true;
                    }
                    
                    if (safetyViolation)
                    {
                        // Reduce intensity immediately
                        AdjustExposureIntensity(currentIntensity * 0.5f);
                        
                        // If still unsafe after delay, emergency stop
                        yield return new WaitForSeconds(emergencyStopDelay);
                        
                        var newVitals = vitalsIntegration.GetCurrentVitals();
                        if (newVitals != null && 
                            (newVitals.heartRate > maxHeartRateThreshold || 
                             newVitals.spo2 < minSpO2Threshold ||
                             vitalsIntegration.GetCurrentStressLevel() > maxStressThreshold))
                        {
                            EmergencyStop();
                            yield break;
                        }
                    }
                }
                
                yield return new WaitForSeconds(1f); // Check every second
            }
        }
        
        void HandleVitalsUpdate(VitalsIntegration.VitalsData vitals)
        {
            if (!isActive || isEmergencyStopped)
                return;
            
            // Auto-adjust intensity based on vitals (if not in emergency)
            float stressLevel = vitalsIntegration.GetCurrentStressLevel();
            
            // Reduce intensity if stress is high
            if (stressLevel > 0.6f)
            {
                float targetIntensity = currentIntensity * (1f - stressLevel * 0.3f);
                AdjustExposureIntensity(Mathf.Max(0.1f, targetIntensity));
            }
            // Increase intensity if user is comfortable
            else if (stressLevel < 0.3f && currentIntensity < maxIntensity)
            {
                float targetIntensity = currentIntensity + intensityChangeRate * 2f;
                AdjustExposureIntensity(Mathf.Min(maxIntensity, targetIntensity));
            }
        }
        
        void HandleVitalsAnomaly(string anomaly)
        {
            Debug.LogWarning($"Vitals anomaly during exposure: {anomaly}");
            
            // Reduce intensity on any anomaly
            AdjustExposureIntensity(currentIntensity * 0.7f);
        }
        
        public void AdjustExposureIntensity(float newIntensity)
        {
            newIntensity = Mathf.Clamp01(newIntensity);
            
            if (Mathf.Abs(currentIntensity - newIntensity) > 0.01f)
            {
                currentIntensity = newIntensity;
                UpdateExposureLevel(currentIntensity);
                OnIntensityChanged?.Invoke(currentIntensity);
                
                Debug.Log($"Exposure intensity adjusted to: {currentIntensity:F2}");
            }
        }
        
        void UpdateExposureLevel(float intensity)
        {
            // Find appropriate exposure level
            ExposureLevel currentLevel = null;
            for (int i = exposureLevels.Length - 1; i >= 0; i--)
            {
                if (intensity >= exposureLevels[i].intensityThreshold)
                {
                    currentLevel = exposureLevels[i];
                    break;
                }
            }
            
            if (currentLevel == null && exposureLevels.Length > 0)
            {
                currentLevel = exposureLevels[0];
            }
            
            if (currentLevel != null)
            {
                ApplyExposureLevel(currentLevel, intensity);
            }
        }
        
        void ApplyExposureLevel(ExposureLevel level, float intensity)
        {
            // Activate/deactivate objects
            foreach (var obj in exposureObjects)
            {
                if (obj != null)
                {
                    bool shouldBeActive = Array.Exists(level.objectsToActivate, x => x == obj);
                    obj.SetActive(shouldBeActive);
                    
                    // Adjust object properties based on intensity
                    if (shouldBeActive)
                    {
                        var renderer = obj.GetComponent<Renderer>();
                        if (renderer != null)
                        {
                            var material = renderer.material;
                            if (material.HasProperty("_Alpha"))
                            {
                                material.SetFloat("_Alpha", intensity);
                            }
                        }
                        
                        // Scale objects based on intensity
                        obj.transform.localScale = Vector3.one * (0.5f + intensity * 0.5f);
                    }
                }
            }
            
            // Adjust audio
            foreach (var audioSource in exposureAudioSources)
            {
                if (audioSource != null)
                {
                    audioSource.volume = intensity * 0.8f;
                    
                    // Play appropriate audio clip
                    if (level.audioClips.Length > 0)
                    {
                        var targetClip = level.audioClips[0];
                        if (audioSource.clip != targetClip)
                        {
                            audioSource.clip = targetClip;
                            audioSource.Play();
                        }
                    }
                }
            }
            
            // Adjust lighting
            foreach (var light in sceneLights)
            {
                if (light != null)
                {
                    light.intensity = level.lightIntensity * intensity;
                    light.color = Color.Lerp(Color.white, level.lightColor, intensity);
                }
            }
            
            // Adjust particle effects
            foreach (var particles in exposureEffects)
            {
                if (particles != null)
                {
                    var emission = particles.emission;
                    emission.rateOverTime = level.particleEmissionRate * intensity;
                }
            }
        }
        
        void SetExposureObjectsActive(bool active)
        {
            foreach (var obj in exposureObjects)
            {
                if (obj != null)
                    obj.SetActive(active);
            }
        }
        
        void StopAllAudio()
        {
            foreach (var audioSource in exposureAudioSources)
            {
                if (audioSource != null)
                    audioSource.Stop();
            }
        }
        
        void StopAllEffects()
        {
            foreach (var particles in exposureEffects)
            {
                if (particles != null)
                    particles.Stop();
            }
        }
        
        IEnumerator FadeOutExposure()
        {
            float fadeTime = 2f;
            float elapsedTime = 0f;
            float startIntensity = currentIntensity;
            
            while (elapsedTime < fadeTime)
            {
                elapsedTime += Time.deltaTime;
                float fadeIntensity = Mathf.Lerp(startIntensity, 0f, elapsedTime / fadeTime);
                UpdateExposureLevel(fadeIntensity);
                yield return null;
            }
            
            SetExposureObjectsActive(false);
            StopAllAudio();
            StopAllEffects();
        }
        
        IEnumerator ShowEmergencyMessage()
        {
            // Show emergency UI for 5 seconds
            var emergencyUI = FindObjectOfType<EmergencyUI>();
            if (emergencyUI != null)
            {
                emergencyUI.ShowEmergencyAlert("Exposure therapy stopped for safety reasons");
            }
            
            yield return new WaitForSeconds(5f);
            
            // Reset emergency state after cooldown
            yield return new WaitForSeconds(30f);
            isEmergencyStopped = false;
        }
        
        public void SetPhobiaType(PhobiaType newType)
        {
            if (!isActive)
            {
                phobiaType = newType;
                Debug.Log($"Phobia type set to: {phobiaType}");
            }
        }
        
        public void SetSafetyThresholds(float maxHR, float minSpO2, float maxStress)
        {
            maxHeartRateThreshold = maxHR;
            minSpO2Threshold = minSpO2;
            maxStressThreshold = maxStress;
            
            Debug.Log($"Safety thresholds updated: HR<{maxHR}, SpO2>{minSpO2}, Stress<{maxStress}");
        }
        
        void OnDestroy()
        {
            // Unsubscribe from events
            if (vitalsIntegration != null)
            {
                VitalsIntegration.OnVitalsReceived -= HandleVitalsUpdate;
                VitalsIntegration.OnAnomalyDetected -= HandleVitalsAnomaly;
            }
            
            // Stop any running coroutines
            StopAllCoroutines();
        }
        
        void OnApplicationPause(bool pauseStatus)
        {
            if (pauseStatus && isActive)
            {
                StopExposure();
            }
        }
    }
}