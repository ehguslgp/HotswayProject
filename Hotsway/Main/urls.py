# main/urls.py
from django.urls import path
from django.contrib.auth.views import LoginView
from . import views

app_name = 'main'  # 네임스페이스 추가

urlpatterns = [
    # DASHBOARD 메인화면(DashBoard)
    path('dashboard/', views.dashboard, name='dashboard'),
    # DASHBOARD 기기 상태 조회화면 (DashBoard 용)
    path('device_dash/', views.device_dash, name='device_dash'),
    # DASHBOARD 기기 이력 조회화면(DashBoard 용)
    path('device_dash_detail/', views.device_dash_detail, name='device_dash_detail'),

    # Device 관리화면
    path('manage_device_main/', views.manage_device_main, name='manage_device_main'),
    # Device 관리화면(기기 등록)
    path('manage_device_register/', views.manage_device_register, name='manage_device_register'),
    # Device 수정
    path('manage_device_modify/', views.manage_device_modify, name='manage_device_modify'),   
    # Device 삭제
    path('manage_device_delete/', views.manage_device_delete, name='manage_device_delete'),       
    # Device 리스트 조회 (로그인 사용자가 보유한 전체 Device 리스트)
    path('manage_device_list/', views.manage_device_list, name='manage_device_list'), 

    path('manage_device_detail/', views.manage_device_detail, name='manage_device_detail'),     
    # Device 관리 작업 결과
    path('manage_device_result/', views.manage_device_result, name='manage_device_result'),

    # 회원정보 관리
    path('modify_user_info/', views.modify_user_info, name='modify_user_info'), 

    # (사용자) 실시간 제어
    path('control_device_realtime/', views.control_device_realtime, name='control_device_realtime'),
    path('control_device/', views.control_device_view, name='control_device_view'),

    # 업체연락
    path('about/', views.about, name='about'),
    path('device/<str:mac>/', views.device_detail_user, name='device_detail_user'),
]