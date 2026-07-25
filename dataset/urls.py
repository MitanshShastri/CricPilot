from django.urls import path
from . import views

app_name = "dataset"

urlpatterns = [
    # World Cup Archives
    path("", views.overview, name="overview"),
    path("matches/", views.matches_view, name="matches"),
    path("teams/", views.teams_view, name="teams"),
    path("teams/<str:team>/", views.team_detail, name="team_detail"),
    path("venues/", views.venues_view, name="venues"),
    path("venues/<str:venue>/", views.venue_detail, name="venue_detail"),
    path("editions/", views.editions_view, name="editions"),
    path("editions/<str:year>/", views.edition_detail, name="edition_detail"),
    path("editions/<str:year>/champion/", views.champion_run, name="champion_run"),

    # World Cup Moments
    path("moments/", views.moments_index, name="moments_index"),
    path("moments/<str:slug>/", views.moment_detail, name="moment_detail"),

    # Data Center / Summary
    path("summary/", views.summary_index, name="summary"),
    path("summary/upload/", views.csv_upload, name="csv_upload"),
    path("summary/upload/result/", views.csv_summary, name="csv_summary"),
    path("summary/upload/clear/", views.csv_clear, name="csv_clear"),
    path("summary/<str:slug>/", views.summary_detail, name="summary_detail"),
]
