package com.ayursutra.app.questionnaire

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PreTherapyScreen(
    onNavigateBack: () -> Unit,
    viewModel: QuestionnaireViewModel = hiltViewModel()
) {
    val uiState by viewModel.uiState.collectAsState()
    
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
    ) {
        TopAppBar(
            title = { Text("Pre-Therapy Assessment") },
            navigationIcon = {
                IconButton(onClick = onNavigateBack) {
                    Icon(Icons.Default.ArrowBack, "Back")
                }
            }
        )
        
        LazyColumn(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            items(uiState.preTherapyQuestions) { question ->
                QuestionCard(
                    question = question,
                    onAnswerChanged = { answer ->
                        viewModel.updatePreTherapyAnswer(question.id, answer)
                    }
                )
            }
        }
        
        Button(
            onClick = { viewModel.submitPreTherapyQuestionnaire() },
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 16.dp),
            enabled = uiState.canSubmitPreTherapy
        ) {
            if (uiState.isSubmitting) {
                CircularProgressIndicator(modifier = Modifier.size(20.dp))
            } else {
                Text("Get AI Recommendations")
            }
        }
        
        uiState.preTherapyRecommendation?.let { recommendation ->
            RecommendationCard(recommendation = recommendation)
        }
    }
}

@Composable
fun QuestionCard(
    question: Question,
    onAnswerChanged: (String) -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        elevation = CardDefaults.cardElevation(defaultElevation = 4.dp)
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            Text(
                text = question.text,
                style = MaterialTheme.typography.bodyLarge,
                fontWeight = FontWeight.Medium
            )
            
            Spacer(modifier = Modifier.height(8.dp))
            
            when (question.type) {
                QuestionType.MULTIPLE_CHOICE -> {
                    question.options.forEach { option ->
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            RadioButton(
                                selected = question.answer == option,
                                onClick = { onAnswerChanged(option) }
                            )
                            Text(text = option)
                        }
                    }
                }
                QuestionType.TEXT -> {
                    OutlinedTextField(
                        value = question.answer,
                        onValueChange = onAnswerChanged,
                        modifier = Modifier.fillMaxWidth(),
                        placeholder = { Text("Enter your response...") }
                    )
                }
                QuestionType.SCALE -> {
                    var sliderValue by remember { mutableStateOf(question.answer.toFloatOrNull() ?: 5f) }
                    Slider(
                        value = sliderValue,
                        onValueChange = { 
                            sliderValue = it
                            onAnswerChanged(it.toInt().toString())
                        },
                        valueRange = 1f..10f,
                        steps = 8
                    )
                    Text("Rating: ${sliderValue.toInt()}/10")
                }
            }
        }
    }
}

@Composable
fun RecommendationCard(recommendation: TherapyRecommendation) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer
        )
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            Text(
                text = "AI Recommendation",
                style = MaterialTheme.typography.headlineSmall,
                fontWeight = FontWeight.Bold
            )
            
            Spacer(modifier = Modifier.height(8.dp))
            
            Text(
                text = "Recommended Therapy: ${recommendation.therapyName}",
                style = MaterialTheme.typography.bodyLarge,
                fontWeight = FontWeight.Medium
            )
            
            Text(
                text = "Confidence: ${recommendation.confidence}%",
                style = MaterialTheme.typography.bodyMedium
            )
            
            Spacer(modifier = Modifier.height(8.dp))
            
            Text(
                text = "Reasoning:",
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium
            )
            Text(
                text = recommendation.reasoning,
                style = MaterialTheme.typography.bodySmall
            )
            
            if (recommendation.precautions.isNotEmpty()) {
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "Precautions:",
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.Medium
                )
                recommendation.precautions.forEach { precaution ->
                    Text(
                        text = "• $precaution",
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }
        }
    }
}