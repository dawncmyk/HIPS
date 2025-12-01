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
]