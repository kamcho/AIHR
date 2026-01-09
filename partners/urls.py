from django.urls import path
from . import views, api_views


urlpatterns = [
    path('dashboard/', views.PartnerDashboardView.as_view(), name='dashboard'),
    path('jobs/initialize/', views.InitializeJob.as_view(), name='initialize_job'),
    path('jobs/<int:pk>/create/', views.CreateJobView.as_view(), name='create_job'),
    path('jobs/<int:pk>/', views.JobDetailView.as_view(), name='job_details'),
    path('jobs/<int:pk>/edit/', views.EditJobView.as_view(), name='edit_job'),
    path('jobs/<int:pk>/activate/', views.ActivateJobView.as_view(), name='activate_job'),
    path('jobs/<int:pk>/deactivate/', views.DeactivateJobView.as_view(), name='deactivate_job'),
    path('jobs/<int:job_id>/requirements/', views.JobRequirementsView.as_view(), name='job_requirements'),
    path('jobs/<int:job_id>/requirements/<int:requirement_id>/delete/', views.delete_requirement, name='delete_requirement'),
    path('jobs/<int:job_id>/requirements/<int:requirement_id>/update/', views.update_requirement, name='update_requirement'),
    path('applications/<int:pk>/', views.ApplicationDetailView.as_view(), name='application_details'),
    path('applications/<int:pk>/status/', views.UpdateApplicationStatusView.as_view(), name='update_application_status'),
    path('jobs/<int:job_id>/create-google-form/', views.CreateGoogleFormView.as_view(), name='create_google_form'),
    path('jobs/<int:job_id>/sync-responses/', views.sync_form_responses, name='sync_form_responses'),
    path('recruiting-dash/', views.RecruitingDash.as_view(), name='recruiting_dash'),
    path('ai-processing/', views.ai_processing, name='ai_processing'),
    # path('profile/', views.partner_profile, name='profile'),
    # path('profile/edit/', views.edit_partner_profile, name='edit_profile'),
    # path('jobs/', views.job_list, name='job_list'),
    # path('candidates/', views.candidate_list, name='candidate_list'),
    # path('candidates/<int:pk>/', views.candidate_detail, name='candidate_detail'),
    # API endpoints
    path('api/applications/bulk-extract/', api_views.bulk_extract_applications, name='bulk_extract_applications'),
] 