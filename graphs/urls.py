from django.urls import path
from . import views

app_name = "graphs"

urlpatterns = [
    path("", views.index, name="index"),
    path("<str:category>/", views.category_menu, name="category"),
    path("<str:category>/<str:chart>/", views.chart_detail, name="chart_detail"),
]
