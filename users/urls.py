from django.urls import path
from . import views


urlpatterns = [
    path('', views.LandingPageView.as_view(), name='landing'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('register/', views.UserRegistrationView.as_view()  , name='register'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('profile/edit/', views.UserProfileEditView.as_view(), name='edit_profile'),
    path('settings/', views.UserSettingsView.as_view(), name='settings'),
    path('send-otp/', views.send_otp, name='send-otp'),
    path('verify-otp/', views.verify_otp, name='verify-otp'),
    
   
    # User-related endpoints will be added here
] 