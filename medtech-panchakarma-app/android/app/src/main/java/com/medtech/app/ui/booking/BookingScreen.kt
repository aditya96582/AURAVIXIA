package com.medtech.app.ui.booking

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.DateTimeFormatter

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BookingScreen(
    onNavigateBack: () -> Unit
) {
    var selectedTherapy by remember { mutableStateOf<String?>(null) }
    var selectedDate by remember { mutableStateOf<LocalDate?>(null) }
    var selectedTime by remember { mutableStateOf<LocalTime?>(null) }
    var selectedVendor by remember { mutableStateOf<String?>(null) }
    
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Book Therapy") },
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
                BookingStep(
                    title = "Select Therapy",
                    isCompleted = selectedTherapy != null
                ) {
                    TherapySelection(
                        selectedTherapy = selectedTherapy,
                        onTherapySelected = { selectedTherapy = it }
                    )
                }
            }
            
            if (selectedTherapy != null) {
                item {
                    BookingStep(
                        title = "Choose Date",
                        isCompleted = selectedDate != null
                    ) {
                        DateSelection(
                            selectedDate = selectedDate,
                            onDateSelected = { selectedDate = it }
                        )
                    }
                }
            }
            
            if (selectedDate != null) {
                item {
                    BookingStep(
                        title = "Select Time",
                        isCompleted = selectedTime != null
                    ) {
                        TimeSelection(
                            selectedTime = selectedTime,
                            onTimeSelected = { selectedTime = it }
                        )
                    }
                }
            }
            
            if (selectedTime != null) {
                item {
                    BookingStep(
                        title = "Choose Vendor",
                        isCompleted = selectedVendor != null
                    ) {
                        VendorSelection(
                            selectedVendor = selectedVendor,
                            onVendorSelected = { selectedVendor = it }
                        )
                    }
                }
            }
            
            if (selectedVendor != null) {
                item {
                    BookingSummary(
                        therapy = selectedTherapy!!,
                        date = selectedDate!!,
                        time = selectedTime!!,
                        vendor = selectedVendor!!
                    )
                }
                
                item {
                    Button(
                        onClick = { /* Navigate to payment */ },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Proceed to Payment")
                    }
                }
            }
        }
    }
}

@Composable
fun BookingStep(
    title: String,
    isCompleted: Boolean,
    content: @Composable () -> Unit
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                verticalAlignment = Alignment.CenterVertically
            ) {
                Icon(
                    imageVector = if (isCompleted) Icons.Default.CheckCircle else Icons.Default.RadioButtonUnchecked,
                    contentDescription = null,
                    tint = if (isCompleted) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.6f)
                )
                
                Spacer(modifier = Modifier.width(8.dp))
                
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
            }
            
            Spacer(modifier = Modifier.height(12.dp))
            
            content()
        }
    }
}

@Composable
fun TherapySelection(
    selectedTherapy: String?,
    onTherapySelected: (String) -> Unit
) {
    val therapies = listOf("Abhyanga", "Shirodhara", "Swedana", "Red Light Therapy", "Sound Therapy")
    
    LazyRow(
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(therapies) { therapy ->
            FilterChip(
                selected = selectedTherapy == therapy,
                onClick = { onTherapySelected(therapy) },
                label = { Text(therapy) }
            )
        }
    }
}

@Composable
fun DateSelection(
    selectedDate: LocalDate?,
    onDateSelected: (LocalDate) -> Unit
) {
    val dates = (0..6).map { LocalDate.now().plusDays(it.toLong()) }
    
    LazyRow(
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(dates) { date ->
            val isSelected = selectedDate == date
            Card(
                onClick = { onDateSelected(date) },
                colors = CardDefaults.cardColors(
                    containerColor = if (isSelected) MaterialTheme.colorScheme.primary 
                                   else MaterialTheme.colorScheme.surface
                )
            ) {
                Column(
                    modifier = Modifier.padding(12.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        text = date.format(DateTimeFormatter.ofPattern("MMM")),
                        style = MaterialTheme.typography.bodySmall,
                        color = if (isSelected) MaterialTheme.colorScheme.onPrimary 
                               else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
                    )
                    Text(
                        text = date.dayOfMonth.toString(),
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = if (isSelected) MaterialTheme.colorScheme.onPrimary 
                               else MaterialTheme.colorScheme.onSurface
                    )
                    Text(
                        text = date.format(DateTimeFormatter.ofPattern("EEE")),
                        style = MaterialTheme.typography.bodySmall,
                        color = if (isSelected) MaterialTheme.colorScheme.onPrimary 
                               else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
                    )
                }
            }
        }
    }
}

@Composable
fun TimeSelection(
    selectedTime: LocalTime?,
    onTimeSelected: (LocalTime) -> Unit
) {
    val times = listOf(
        LocalTime.of(9, 0),
        LocalTime.of(10, 30),
        LocalTime.of(12, 0),
        LocalTime.of(14, 0),
        LocalTime.of(15, 30),
        LocalTime.of(17, 0)
    )
    
    LazyRow(
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(times) { time ->
            FilterChip(
                selected = selectedTime == time,
                onClick = { onTimeSelected(time) },
                label = { 
                    Text(time.format(DateTimeFormatter.ofPattern("HH:mm"))) 
                }
            )
        }
    }
}

@Composable
fun VendorSelection(
    selectedVendor: String?,
    onVendorSelected: (String) -> Unit
) {
    val vendors = listOf(
        Vendor("Dr. Priya Sharma", "Ayurvedic Specialist", "4.8", "₹2,500"),
        Vendor("Dr. Rajesh Kumar", "Panchakarma Expert", "4.9", "₹3,000"),
        Vendor("Dr. Meera Patel", "Wellness Consultant", "4.7", "₹2,200")
    )
    
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        vendors.forEach { vendor ->
            VendorCard(
                vendor = vendor,
                isSelected = selectedVendor == vendor.name,
                onSelected = { onVendorSelected(vendor.name) }
            )
        }
    }
}

@Composable
fun VendorCard(
    vendor: Vendor,
    isSelected: Boolean,
    onSelected: () -> Unit
) {
    Card(
        onClick = onSelected,
        colors = CardDefaults.cardColors(
            containerColor = if (isSelected) MaterialTheme.colorScheme.primaryContainer 
                           else MaterialTheme.colorScheme.surface
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = vendor.name,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = vendor.specialization,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.Star,
                        contentDescription = null,
                        modifier = Modifier.size(16.dp),
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Text(
                        text = vendor.rating,
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }
            
            Text(
                text = vendor.price,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.primary
            )
        }
    }
}

@Composable
fun BookingSummary(
    therapy: String,
    date: LocalDate,
    time: LocalTime,
    vendor: String
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer
        )
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Text(
                text = "Booking Summary",
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.Bold
            )
            
            Spacer(modifier = Modifier.height(12.dp))
            
            SummaryRow("Therapy", therapy)
            SummaryRow("Date", date.format(DateTimeFormatter.ofPattern("MMM dd, yyyy")))
            SummaryRow("Time", time.format(DateTimeFormatter.ofPattern("HH:mm")))
            SummaryRow("Practitioner", vendor)
            
            Divider(modifier = Modifier.padding(vertical = 8.dp))
            
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = "Total Amount",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = "₹2,500",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.primary
                )
            }
        }
    }
}

@Composable
fun SummaryRow(label: String, value: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
        )
        Text(
            text = value,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Medium
        )
    }
}

data class Vendor(
    val name: String,
    val specialization: String,
    val rating: String,
    val price: String
)