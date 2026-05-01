package com.medtech.app.network

import retrofit2.Response
import retrofit2.http.*

interface ApiService {
    
    @POST("auth/login")
    suspend fun login(@Body request: LoginRequest): Response<AuthResponse>
    
    @POST("auth/register")
    suspend fun register(@Body request: RegisterRequest): Response<AuthResponse>
    
    @GET("auth/profile")
    suspend fun getProfile(): Response<User>
    
    @POST("vitals/ingest")
    suspend fun ingestVitals(@Body vitals: VitalsData): Response<Unit>
    
    @GET("vitals/latest")
    suspend fun getLatestVitals(): Response<VitalsData>
    
    @POST("ai/recommend")
    suspend fun getRecommendations(@Body request: QuestionnaireRequest): Response<RecommendationResponse>
    
    @GET("bookings")
    suspend fun getBookings(): Response<List<Booking>>
    
    @POST("bookings")
    suspend fun createBooking(@Body request: CreateBookingRequest): Response<Booking>
    
    @POST("payments/create-order")
    suspend fun createPaymentOrder(@Body request: CreateOrderRequest): Response<PaymentOrder>
}

data class LoginRequest(
    val email: String,
    val password: String
)

data class RegisterRequest(
    val email: String,
    val password: String,
    val name: String
)

data class AuthResponse(
    val user: User,
    val accessToken: String,
    val refreshToken: String,
    val expiresIn: Int
)

data class User(
    val id: String,
    val email: String,
    val name: String,
    val phone: String? = null
)

data class VitalsData(
    val heartRate: Int,
    val spo2: Int,
    val ecgValue: Float,
    val timestamp: String,
    val deviceId: String? = null
)

data class QuestionnaireRequest(
    val userId: String,
    val responses: List<QuestionnaireResponse>
)

data class QuestionnaireResponse(
    val questionId: String,
    val answer: String
)

data class RecommendationResponse(
    val userId: String,
    val recommendations: List<TherapyRecommendation>,
    val overallConfidence: Float,
    val generatedAt: String
)

data class TherapyRecommendation(
    val therapyType: String,
    val therapyName: String,
    val intensity: Int,
    val durationMinutes: Int,
    val frequencyPerWeek: Int,
    val confidenceScore: Float,
    val reasoning: String
)

data class Booking(
    val id: String,
    val userId: String,
    val therapyType: String,
    val therapyName: String,
    val scheduledDate: String,
    val duration: Int,
    val status: String,
    val amount: Float
)

data class CreateBookingRequest(
    val therapyType: String,
    val therapyName: String,
    val scheduledDate: String,
    val duration: Int,
    val vendorId: String? = null
)

data class CreateOrderRequest(
    val amount: Float,
    val bookingId: String,
    val currency: String = "INR"
)

data class PaymentOrder(
    val orderId: String,
    val amount: Float,
    val currency: String,
    val razorpayOrderId: String
)