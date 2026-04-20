from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("rooms.urls")),
    path("accounts/", include("accounts.urls")),
    path("sessions/", include("lab_sessions.urls")),
]
