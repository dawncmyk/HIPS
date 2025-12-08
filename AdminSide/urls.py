from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login, name='adminside_login'),
    
    # Dashboard
    path('dashboard/', views.adminside_dashboard, name='adminside_dashboard'),
    path('dashboard/stats/', views.get_dashboard_stats, name='get_dashboard_stats'),
    
    # Claims Management
    path('claims/', views.adminside_claims, name='adminside_claims'),
    path('claims/get_all/', views.get_all_claims, name='get_all_claims'),
    path('claims/approve/', views.approve_claim, name='approve_claim'),
    path('claims/reject/', views.reject_claim, name='reject_claim'),
    
    # Plans Management
    path('plans/', views.adminside_plans, name='adminside_plans'),
    path('plans/create/', views.create_plan, name='create_plan'),
    path('plans/update/<int:plan_id>/', views.update_plan, name='update_plan'),
    path('plans/delete/<int:plan_id>/', views.delete_plan, name='delete_plan'),
    path('plans/<int:plan_id>/subscribers/', views.get_plan_subscribers, name='get_plan_subscribers'),
    
    # User Management
    path('usermanage/', views.adminside_usermanage, name='adminside_usermanage'),
    path('user_application/<int:user_id>/', views.user_application_detail, name='user_application_detail'),
    path('usermanage/profiles/', views.get_user_profiles, name='get_user_profiles'),
    path('usermanage/update_status/<int:user_id>/', views.update_user_status, name='update_user_status'),
    path('update_application_status/<int:user_id>/', views.update_application_status, name='update_application_status'),
    
    # REMOVED: path('payment/', views.adminside_payment, name='adminside_payment'),
    # REMOVED: path('reports/', views.adminside_reports, name='adminside_reports'),

    # User Details
    path('get_user_details/<int:user_id>/', views.get_user_details, name='get_user_details'),
    
    # Additional views
    path('get_all_users/', views.get_all_users, name='get_all_users'),
    path('approve_user_profile/<int:profile_id>/', views.approve_user_profile, name='approve_user_profile'),
    path('reject_user_profile/<int:profile_id>/', views.reject_user_profile, name='reject_user_profile'),
    path('get_claim_statistics/', views.get_claim_statistics, name='get_claim_statistics'),
]