"""
URL routing for AfriYield backend
"""

from django.contrib import admin
import app.admin  # Load custom admin dashboard and analytics
from django.urls import path, include
from rest_framework.routers import DefaultRouter

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('app.api.urls')),
]
