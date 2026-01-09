from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'evaluations', views.ApplicationEvaluationViewSet, basename='evaluation')

app_name = 'api'

urlpatterns = [
    path('', include(router.urls)),
    path('login/', views.basic_auth_login, name='api_login'),
    path('applications/<int:application_id>/process/', views.process_application, name='process_application'),
    path('applications/bulk-process/', views.process_multiple_applications, name='process_multiple_applications'),
] 