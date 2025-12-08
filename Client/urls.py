
# #Client\urls.py

# from django.urls import path
# from . import views

# urlpatterns = [
#     path('', views.home, name='home'),
#     path('login/', views.client_login, name='client_login'),
#     path('register/', views.client_register, name='client_register'),
#     path('verify/<int:user_id>/', views.verify_email, name='verify_email'),
#     path('resend/<int:user_id>/', views.resend_code, name='resend_code'),
#     path('setup-face/', views.setup_facerecog_view, name='setup_facerecog'),
#     path('save-face/', views.save_face, name='save_face'),
# ]

#Client\urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.client_login, name='client_login'),
    path('password-login/', views.password_login, name='password_login'),
    path('face-login/', views.face_login, name='face_login'),
    path('register/', views.client_register, name='client_register'),
    path('verify/<int:user_id>/', views.verify_email, name='verify_email'),
    path('resend/<int:user_id>/', views.resend_code, name='resend_code'),
    path('setup-face/', views.setup_facerecog_view, name='setup_facerecog'),
    path('save-face/', views.save_face, name='save_face'),

    path('personalinfo/', views.client_personalinfo, name='client_personalinfo'),
    path('save-personal-info/', views.save_personal_info, name='save_personal_info'),
    
    path('dashboard/', views.client_dashboard, name='client_dashboard'),
    
    path('profile/', views.client_profile, name='client_profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    
    path('insurance-plan/', views.client_insurance_plan, name='client_insurance_plan'),
    path('insurance-plan/choose-insurance-plan', views.client_choose_insurance_plan, name='client_choose_insurance_plan'),
    path('insurance-plan/save/', views.save_insurance_plan, name='save_insurance_plan'),
    
    path('claims/', views.client_claims, name='client_claims'),
    path('claims/submit/', views.submit_claim, name='submit_claim'),
    path('claims/history/', views.get_claim_history, name='get_claim_history'),
    path('claims/verify-face/', views.verify_face_for_claim, name='verify_face_for_claim'),
    # Optional: Add a login redirect helper
    path('login-redirect/', views.login_redirect, name='login_redirect'),
]