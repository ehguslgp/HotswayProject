from django.urls import path
from . import views

urlpatterns = [
    path('accounts/signup/', views.api_signup, name='api-signup'),
]
