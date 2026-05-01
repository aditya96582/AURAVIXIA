package com.ayursutra.app.vitals

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.sin

@Composable
fun VitalsGraph() {
    var heartRate by remember { mutableStateOf(72) }
    var spO2 by remember { mutableStateOf(98) }
    
    // Simulate real-time data
    LaunchedEffect(Unit) {
        while (true) {
            kotlinx.coroutines.delay(1000)
            heartRate = (70..85).random()
            spO2 = (96..100).random()
        }
    }
    
    Column {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceEvenly
        ) {
            VitalCard("Heart Rate", "$heartRate", "BPM", Color(0xFFE74C3C))
            VitalCard("SpO₂", "$spO2", "%", Color(0xFF3498DB))
        }
        
        Spacer(modifier = Modifier.height(16.dp))
        
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .height(120.dp)
        ) {
            Canvas(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(16.dp)
            ) {
                val path = Path()
                val width = size.width
                val height = size.height
                val centerY = height / 2
                
                // Draw ECG-like waveform
                for (i in 0..width.toInt() step 4) {
                    val x = i.toFloat()
                    val y = centerY + sin(x * 0.02) * 20 + sin(x * 0.05) * 10
                    
                    if (i == 0) {
                        path.moveTo(x, y)
                    } else {
                        path.lineTo(x, y)
                    }
                }
                
                drawPath(
                    path = path,
                    color = Color(0xFFD4AF37),
                    style = Stroke(width = 2.dp.toPx())
                )
            }
        }
    }
}

@Composable
private fun VitalCard(
    title: String,
    value: String,
    unit: String,
    color: Color
) {
    Card(
        modifier = Modifier.width(120.dp),
        colors = CardDefaults.cardColors(
            containerColor = color.copy(alpha = 0.1f)
        )
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                text = title,
                fontSize = 12.sp,
                color = color
            )
            Text(
                text = value,
                fontSize = 20.sp,
                fontWeight = FontWeight.Bold,
                color = color
            )
            Text(
                text = unit,
                fontSize = 10.sp,
                color = color
            )
        }
    }
}