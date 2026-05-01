package com.ayursutra.app.questionnaire

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class QuestionnaireViewModel @Inject constructor(
    private val questionnaireRepository: QuestionnaireRepository,
    private val aiRepository: AIRepository
) : ViewModel() {
    
    private val _uiState = MutableStateFlow(QuestionnaireUiState())
    val uiState: StateFlow<QuestionnaireUiState> = _uiState.asStateFlow()
    
    init {
        loadPreTherapyQuestions()
    }
    
    private fun loadPreTherapyQuestions() {
        viewModelScope.launch {
            try {
                val questions = questionnaireRepository.getPreTherapyQuestions()
                _uiState.value = _uiState.value.copy(
                    preTherapyQuestions = questions,
                    isLoading = false
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    error = e.message,
                    isLoading = false
                )
            }
        }
    }
    
    fun loadPostTherapyQuestions(therapyId: String) {
        viewModelScope.launch {
            try {
                val questions = questionnaireRepository.getPostTherapyQuestions(therapyId)
                _uiState.value = _uiState.value.copy(
                    postTherapyQuestions = questions,
                    isLoading = false
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    error = e.message,
                    isLoading = false
                )
            }
        }
    }
    
    fun updatePreTherapyAnswer(questionId: String, answer: String) {
        val updatedQuestions = _uiState.value.preTherapyQuestions.map { question ->
            if (question.id == questionId) {
                question.copy(answer = answer)
            } else {
                question
            }
        }
        
        _uiState.value = _uiState.value.copy(
            preTherapyQuestions = updatedQuestions,
            canSubmitPreTherapy = updatedQuestions.all { it.answer.isNotBlank() }
        )
    }
    
    fun updatePostTherapyAnswer(questionId: String, answer: String) {
        val updatedQuestions = _uiState.value.postTherapyQuestions.map { question ->
            if (question.id == questionId) {
                question.copy(answer = answer)
            } else {
                question
            }
        }
        
        _uiState.value = _uiState.value.copy(
            postTherapyQuestions = updatedQuestions,
            canSubmitPostTherapy = updatedQuestions.all { it.answer.isNotBlank() }
        )
    }
    
    fun submitPreTherapyQuestionnaire() {
        viewModelScope.launch {
            try {
                _uiState.value = _uiState.value.copy(isSubmitting = true)
                
                val answers = _uiState.value.preTherapyQuestions.associate { 
                    it.id to it.answer 
                }
                
                val recommendation = aiRepository.getTherapyRecommendation(answers)
                
                _uiState.value = _uiState.value.copy(
                    preTherapyRecommendation = recommendation,
                    isSubmitting = false
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    error = e.message,
                    isSubmitting = false
                )
            }
        }
    }
    
    fun submitPostTherapyQuestionnaire(therapyId: String) {
        viewModelScope.launch {
            try {
                _uiState.value = _uiState.value.copy(isSubmitting = true)
                
                val answers = _uiState.value.postTherapyQuestions.associate { 
                    it.id to it.answer 
                }
                
                val analysis = aiRepository.getPostTherapyAnalysis(therapyId, answers)
                
                _uiState.value = _uiState.value.copy(
                    postTherapyAnalysis = analysis,
                    isSubmitting = false
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    error = e.message,
                    isSubmitting = false
                )
            }
        }
    }
}

data class QuestionnaireUiState(
    val preTherapyQuestions: List<Question> = emptyList(),
    val postTherapyQuestions: List<Question> = emptyList(),
    val preTherapyRecommendation: TherapyRecommendation? = null,
    val postTherapyAnalysis: PostTherapyAnalysis? = null,
    val isLoading: Boolean = true,
    val isSubmitting: Boolean = false,
    val canSubmitPreTherapy: Boolean = false,
    val canSubmitPostTherapy: Boolean = false,
    val error: String? = null
)

data class Question(
    val id: String,
    val text: String,
    val type: QuestionType,
    val options: List<String> = emptyList(),
    val answer: String = ""
)

enum class QuestionType {
    MULTIPLE_CHOICE,
    TEXT,
    SCALE
}

data class TherapyRecommendation(
    val therapyName: String,
    val confidence: Int,
    val reasoning: String,
    val precautions: List<String>,
    val duration: String,
    val frequency: String
)

data class PostTherapyAnalysis(
    val recoveryScore: Int,
    val symptomRelief: Int,
    val recommendations: List<String>,
    val dietSuggestions: List<String>,
    val yogaSuggestions: List<String>,
    val nextTherapyDate: String?
)