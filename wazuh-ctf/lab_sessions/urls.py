from django.urls import path
from lab_sessions import views

urlpatterns = [
    path("start/<slug:room_slug>/", views.start_session, name="start_session"),
    path("stop/<uuid:session_id>/", views.stop_session, name="stop_session"),
    path("status/<uuid:session_id>/", views.session_status, name="session_status"),
    path("extend/<uuid:session_id>/", views.extend_session, name="extend_session"),
]
