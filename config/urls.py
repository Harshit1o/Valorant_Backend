from django.contrib import admin
from django.urls import path
from riot_auth.api import api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", api.urls),
]
