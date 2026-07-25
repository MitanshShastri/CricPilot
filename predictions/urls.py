from django.urls import path
from . import views

app_name = "predictions"

urlpatterns = [
    path("", views.index, name="index"),
    path("elo/", views.elo_ratings, name="elo_ratings"),
    path("qualifiers/", views.qualifiers, name="qualifiers"),
    path("bracket/", views.bracket, name="bracket"),
]
