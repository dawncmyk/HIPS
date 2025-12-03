# AdminSide\urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login, name='adminside_login'),

    path('dashboard/', views.adminside_dashboard, name='adminside_dashboard'),
    
    path('claims/', views.adminside_claims, name='adminside_claims'),
    path('claims/get_all/', views.get_all_claims, name='get_all_claims'),
    path('claims/approve/', views.approve_claim, name='approve_claim'),
    path('claims/reject/', views.reject_claim, name='reject_claim'),

    path('payment/', views.adminside_payment, name='adminside_payment'),
    path('plans/', views.adminside_plans, name='adminside_plans'),
    path('reports/', views.adminside_reports, name='adminside_reports'),
    path('usermanage/', views.adminside_usermanage, name='adminside_usermanage'),
]
