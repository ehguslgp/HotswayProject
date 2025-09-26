# accounts/urls.py
from django.urls import path
from django.contrib.auth.views import LoginView
from django.contrib.auth.views import LogoutView
from . import views 

app_name = 'accounts'  # 네임스페이스 추가

urlpatterns = [
    path('device_delete_page/', views.device_delete_page, name='device-delete-page'),
    path('devices/delete/done/', views.device_delete_done, name='device-delete-done'),
path('login/',  LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', LogoutView.as_view(next_page='/accounts/login/'), name='logout'),  # next_page는 로그아웃 후 이동할 페이지

    path('signup/', views.signup_page, name='signup-page'),      # 회원가입 화면 (관리자 전용)
    path('api/accounts/signup/', views.api_signup, name='api-signup'),  # 회원가입 API (관리자 전용)
    path('devices/register/', views.device_register_page, name='device-register'),
    path('users/<str:username>/edit/', views.user_edit_page, name='user-edit'),
    path('users/', views.user_select_page, name='user-select'),
]
