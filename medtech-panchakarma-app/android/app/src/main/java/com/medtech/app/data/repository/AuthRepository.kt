package com.medtech.app.data.repository

import android.content.SharedPreferences
import com.medtech.app.network.ApiService
import com.medtech.app.network.LoginRequest
import com.medtech.app.network.RegisterRequest
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class AuthRepository @Inject constructor(
    private val apiService: ApiService,
    private val sharedPreferences: SharedPreferences
) {
    
    suspend fun login(email: String, password: String): Result<Unit> {
        return withContext(Dispatchers.IO) {
            try {
                val response = apiService.login(LoginRequest(email, password))
                if (response.isSuccessful) {
                    response.body()?.let { authResponse ->
                        sharedPreferences.edit()
                            .putString("access_token", authResponse.accessToken)
                            .putString("refresh_token", authResponse.refreshToken)
                            .putString("user_id", authResponse.user.id)
                            .putString("user_name", authResponse.user.name)
                            .putString("user_email", authResponse.user.email)
                            .apply()
                        Result.success(Unit)
                    } ?: Result.failure(Exception("Empty response"))
                } else {
                    Result.failure(Exception("Login failed: ${response.message()}"))
                }
            } catch (e: Exception) {
                Result.failure(e)
            }
        }
    }
    
    suspend fun register(email: String, password: String, name: String): Result<Unit> {
        return withContext(Dispatchers.IO) {
            try {
                val response = apiService.register(RegisterRequest(email, password, name))
                if (response.isSuccessful) {
                    response.body()?.let { authResponse ->
                        sharedPreferences.edit()
                            .putString("access_token", authResponse.accessToken)
                            .putString("refresh_token", authResponse.refreshToken)
                            .putString("user_id", authResponse.user.id)
                            .putString("user_name", authResponse.user.name)
                            .putString("user_email", authResponse.user.email)
                            .apply()
                        Result.success(Unit)
                    } ?: Result.failure(Exception("Empty response"))
                } else {
                    Result.failure(Exception("Registration failed: ${response.message()}"))
                }
            } catch (e: Exception) {
                Result.failure(e)
            }
        }
    }
    
    suspend fun isAuthenticated(): Boolean {
        return withContext(Dispatchers.IO) {
            val token = sharedPreferences.getString("access_token", null)
            !token.isNullOrEmpty()
        }
    }
    
    suspend fun logout() {
        withContext(Dispatchers.IO) {
            sharedPreferences.edit().clear().apply()
        }
    }
    
    fun getAccessToken(): String? {
        return sharedPreferences.getString("access_token", null)
    }
}