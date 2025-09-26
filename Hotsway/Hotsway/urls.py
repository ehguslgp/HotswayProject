"""
URL configuration for Hotsway project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from Accounts import views as accounts_views
from Main import views as main_views

urlpatterns = [
    path('admin/'   , admin.site.urls),                                                 # admin 사이트 url(배포시 삭제검토)
    path('api/', include('Accounts.api_urls')),
    path('accounts/', include('Accounts.urls')),                                        # Accounts 앱의 URL 추가
    path('registration/', accounts_views.signup_page, name='registration'),
    path('main/'    , include('Main.urls')),                                            # Main 앱의 URL 추가
    path(''         , main_views.home, name='home'),
]
