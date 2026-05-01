package com.medtech.app.ui.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import com.medtech.app.ui.auth.LoginScreen
import com.medtech.app.ui.auth.RegisterScreen
import com.medtech.app.ui.dashboard.DashboardScreen
import com.medtech.app.ui.vitals.VitalsScreen
import com.medtech.app.ui.therapies.TherapiesScreen
import com.medtech.app.ui.booking.BookingScreen
import com.medtech.app.ui.arvr.ARVRScreen

@Composable
fun AyurSutraNavigation(navController: NavHostController) {
    NavHost(
        navController = navController,
        startDestination = "login"
    ) {
        composable("login") {
            LoginScreen(
                onLoginSuccess = {
                    navController.navigate("dashboard") {
                        popUpTo("login") { inclusive = true }
                    }
                },
                onNavigateToRegister = {
                    navController.navigate("register")
                }
            )
        }
        
        composable("register") {
            RegisterScreen(
                onRegisterSuccess = {
                    navController.navigate("dashboard") {
                        popUpTo("login") { inclusive = true }
                    }
                },
                onNavigateToLogin = {
                    navController.popBackStack()
                }
            )
        }
        
        composable("dashboard") {
            DashboardScreen(
                onNavigateToVitals = {
                    navController.navigate("vitals")
                },
                onNavigateToTherapies = {
                    navController.navigate("therapies")
                },
                onNavigateToBooking = {
                    navController.navigate("booking")
                }
            )
        }
        
        composable("vitals") {
            VitalsScreen(
                onNavigateBack = {
                    navController.popBackStack()
                }
            )
        }
        
        composable("therapies") {
            TherapiesScreen(
                onNavigateBack = {
                    navController.popBackStack()
                },
                onNavigateToARVR = {
                    navController.navigate("arvr")
                }
            )
        }
        
        composable("booking") {
            BookingScreen(
                onNavigateBack = {
                    navController.popBackStack()
                }
            )
        }
        
        composable("arvr") {
            ARVRScreen(
                onNavigateBack = {
                    navController.popBackStack()
                }
            )
        }
    }
}