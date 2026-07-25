from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("rankings/", views.icc_rankings_page, name="icc_rankings"),
]
