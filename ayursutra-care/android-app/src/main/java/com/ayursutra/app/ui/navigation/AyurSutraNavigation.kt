package com.ayursutra.app.ui.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.ayursutra.app.ui.auth.LoginScreen
import com.ayursutra.app.ui.dashboard.DashboardScreen
import com.ayursutra.app.ui.therapies.TherapiesScreen
import com.ayursutra.app.ui.booking.BookingScreen
import com.ayursutra.app.questionnaire.PreTherapyScreen
import com.ayursutra.app.questionnaire.PostTherapyScreen
import com.ayursutra.app.reports.ReportViewer

@Composable
fun AyurSutraNavigation() {
    val navController = rememberNavController()
    
    NavHost(
        navController = navController,
        startDestination = "login"
    ) {
        composable("login") {
            LoginScreen(onLoginSuccess = {
                navController.navigate("dashboard") {
                    popUpTo("login") { inclusive = true }
                }
            })
        }
        
        composable("dashboard") {
            DashboardScreen(
                onNavigateToTherapies = { navController.navigate("therapies") },
                onNavigateToBooking = { navController.navigate("booking") },
                onNavigateToReports = { navController.navigate("reports") }
            )
        }
        
        composable("therapies") {
            TherapiesScreen(
                onTherapySelected = { therapyId ->
                    navController.navigate("pre_questionnaire/$therapyId")
                }
            )
        }
        
        composable("booking") {
            BookingScreen()
        }
        
        composable("pre_questionnaire/{therapyId}") { backStackEntry ->
            val therapyId = backStackEntry.arguments?.getString("therapyId") ?: ""
            PreTherapyScreen(
                therapyId = therapyId,
                onComplete = { navController.navigate("dashboard") }
            )
        }
        
        composable("post_questionnaire/{sessionId}") { backStackEntry ->
            val sessionId = backStackEntry.arguments?.getString("sessionId") ?: ""
            PostTherapyScreen(
                sessionId = sessionId,
                onComplete = { navController.navigate("reports") }
            )
        }
        
        composable("reports") {
            ReportViewer()
        }
    }
}