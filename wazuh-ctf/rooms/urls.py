from django.urls import path
from rooms import views

urlpatterns = [
    path("", views.home, name="home"),
    path("rooms/", views.room_list, name="room_list"),
    path("rooms/<slug:slug>/", views.room_detail, name="room_detail"),
    path("rooms/answer/<int:question_id>/", views.submit_answer, name="submit_answer"),
]
