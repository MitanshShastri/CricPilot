from django.urls import path
from . import views

app_name = "playerstats"

urlpatterns = [
    path("", views.index, name="index"),
    path("batting/", views.edition_batting, name="edition_batting"),
    path("batting/<int:year>/", views.edition_batting_detail, name="edition_batting_detail"),
    path("bowling/", views.edition_bowling, name="edition_bowling"),
    path("bowling/<int:year>/", views.edition_bowling_detail, name="edition_bowling_detail"),
    path("alltime/", views.alltime_index, name="alltime_index"),
    path("alltime/<str:slug>/", views.alltime_detail, name="alltime_detail"),
]
