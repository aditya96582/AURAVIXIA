package com.medtech.app.ui.therapies

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.medtech.app.ui.theme.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TherapiesScreen(
    onNavigateBack: () -> Unit,
    onNavigateToARVR: () -> Unit
) {
    var selectedCategory by remember { mutableStateOf("All") }
    
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Therapies") },
            navigationIcon = {
                IconButton(onClick = onNavigateBack) {
                    Icon(Icons.Default.ArrowBack, contentDescription = "Back")
                }
            }
        )
        
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            item {
                CategoryTabs(
                    selectedCategory = selectedCategory,
                    onCategorySelected = { selectedCategory = it }
                )
            }
            
            items(getTherapiesForCategory(selectedCategory)) { therapy ->
                TherapyCard(
                    therapy = therapy,
                    onStartTherapy = {
                        if (therapy.type == "AR/VR") {
                            onNavigateToARVR()
                        }
                    }
                )
            }
        }
    }
}

@Composable
fun CategoryTabs(
    selectedCategory: String,
    onCategorySelected: (String) -> Unit
) {
    val categories = listOf("All", "Panchakarma", "Light", "Sound", "AR/VR")
    
    ScrollableTabRow(
        selectedTabIndex = categories.indexOf(selectedCategory),
        modifier = Modifier.fillMaxWidth()
    ) {
        categories.forEach { category ->
            Tab(
                selected = selectedCategory == category,
                onClick = { onCategorySelected(category) },
                text = { Text(category) }
            )
        }
    }
}

@Composable
fun TherapyCard(
    therapy: Therapy,
    onStartTherapy: () -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.Top
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = therapy.name,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.SemiBold
                    )
                    
                    Spacer(modifier = Modifier.height(4.dp))
                    
                    Text(
                        text = therapy.description,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
                    )
                }
                
                Icon(
                    imageVector = therapy.icon,
                    contentDescription = therapy.name,
                    tint = therapy.color,
                    modifier = Modifier.size(32.dp)
                )
            }
            
            Spacer(modifier = Modifier.height(16.dp))
            
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                TherapyDetail("Duration", therapy.duration)
                TherapyDetail("Intensity", therapy.intensity)
                TherapyDetail("Benefits", therapy.benefits)
            }
            
            Spacer(modifier = Modifier.height(16.dp))
            
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                OutlinedButton(
                    onClick = { },
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Learn More")
                }
                
                Spacer(modifier = Modifier.width(8.dp))
                
                Button(
                    onClick = onStartTherapy,
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Start Therapy")
                }
            }
        }
    }
}

@Composable
fun TherapyDetail(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(
            text = value,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.SemiBold
        )
        Text(
            text = label,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
        )
    }
}

data class Therapy(
    val name: String,
    val type: String,
    val description: String,
    val duration: String,
    val intensity: String,
    val benefits: String,
    val icon: ImageVector,
    val color: androidx.compose.ui.graphics.Color
)

fun getTherapiesForCategory(category: String): List<Therapy> {
    val allTherapies = listOf(
        Therapy(
            name = "Abhyanga",
            type = "Panchakarma",
            description = "Full body oil massage with warm herbal oils",
            duration = "45 min",
            intensity = "Medium",
            benefits = "Relaxation",
            icon = Icons.Default.Spa,
            color = PrimaryGold
        ),
        Therapy(
            name = "Shirodhara",
            type = "Panchakarma",
            description = "Continuous oil pouring on forehead",
            duration = "30 min",
            intensity = "Low",
            benefits = "Stress Relief",
            icon = Icons.Default.WaterDrop,
            color = SecondaryBlue
        ),
        Therapy(
            name = "Red Light Therapy",
            type = "Light",
            description = "Therapeutic red light for healing",
            duration = "20 min",
            intensity = "High",
            benefits = "Healing",
            icon = Icons.Default.Lightbulb,
            color = LightTherapyYellow
        ),
        Therapy(
            name = "Binaural Beats",
            type = "Sound",
            description = "Brainwave synchronization therapy",
            duration = "30 min",
            intensity = "Low",
            benefits = "Focus",
            icon = Icons.Default.Headphones,
            color = SoundTherapyPurple
        ),
        Therapy(
            name = "Phobia Exposure",
            type = "AR/VR",
            description = "Virtual reality exposure therapy",
            duration = "15 min",
            intensity = "Variable",
            benefits = "Confidence",
            icon = Icons.Default.Visibility,
            color = ARVRTherapyCyan
        ),
        Therapy(
            name = "Meditation VR",
            type = "AR/VR",
            description = "Immersive meditation experience",
            duration = "20 min",
            intensity = "Low",
            benefits = "Mindfulness",
            icon = Icons.Default.SelfImprovement,
            color = ARVRTherapyCyan
        )
    )
    
    return if (category == "All") {
        allTherapies
    } else {
        allTherapies.filter { it.type == category }
    }
}