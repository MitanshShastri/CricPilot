import pandas as pd
from django.shortcuts import render
from core.data import get_matches, get_icc_rankings
from core.utils import df_to_table


def home(request):
    df = get_matches()
    context = {
        "active": "home",
        "editions": df["Year"].nunique(),
        "matches": len(df),
        "teams": len(pd.unique(df[["Team1", "Team2"]].values.ravel())),
        "venues": df["Venue"].nunique(),
    }
    return render(request, "core/home.html", context)


def rankings(request):
    df = get_icc_rankings().sort_values("Rank")
    context = {
        "active": "rankings",
        "top_team": df.iloc[0]["Team"],
        "top_rating": df.iloc[0]["Rating"],
        "team_count": len(df),
        "table": df_to_table(df, flag_columns=["Team"]),
    }
    return render(request, "core/rankings.html", context)


def icc_rankings_page(request):
    from core.data import get_icc_rankings
    from core.utils import df_to_table

    rankings = get_icc_rankings().sort_values("Rank")
    top_team = rankings.iloc[0]

    context = {
        "active": "rankings",
        "team_count": len(rankings),
        "top_team": top_team["Team"],
        "top_rating": top_team["Rating"],
        "table": df_to_table(rankings, flag_columns=["Team"]),
    }
    return render(request, "core/icc_rankings.html", context)
