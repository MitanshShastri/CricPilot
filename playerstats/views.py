from django.shortcuts import render
from django.http import Http404
from core.data import (
    get_batting_stats, get_bowling_stats, get_alltime_runs,
    get_alltime_wickets, get_alltime_keepers, get_alltime_fielders,
    get_alltime_matches,
)
from core.utils import df_to_table

ALLTIME_RECORDS = {
    "most-runs": {"title": "Most Runs in WC History", "getter": get_alltime_runs, "sort": "Runs", "icon": "target"},
    "most-wickets": {"title": "Most Wickets in WC History", "getter": get_alltime_wickets, "sort": "Wickets", "icon": "zap"},
    "most-dismissals": {"title": "Most Dismissals by a WK", "getter": get_alltime_keepers, "sort": "Dismissed", "icon": "shield"},
    "most-catches": {"title": "Most Catches as a Fielder", "getter": get_alltime_fielders, "sort": "Catches", "icon": "circle_dot"},
    "most-matches": {"title": "Most Matches Played", "getter": get_alltime_matches, "sort": "Matches", "icon": "swords"},
}


def index(request):
    batting = get_batting_stats()
    bowling = get_bowling_stats()
    context = {
        "active": "stats",
        "editions": batting["Year"].nunique(),
        "batters_tracked": len(batting),
        "bowlers_tracked": len(bowling),
        "records": len(ALLTIME_RECORDS),
    }
    return render(request, "playerstats/index.html", context)


def edition_batting(request):
    df = get_batting_stats()
    years = sorted(df["Year"].unique())
    return render(request, "playerstats/edition_list.html", {
        "active": "stats", "years": years, "kind": "batting", "kind_label": "Batting",
    })


def edition_batting_detail(request, year):
    df = get_batting_stats()
    if year not in set(df["Year"].unique()):
        raise Http404("Edition not found")
    edition_df = df[df["Year"] == year]
    return render(request, "playerstats/edition_detail.html", {
        "active": "stats", "year": year, "kind": "batting", "kind_label": "Batting",
        "table": df_to_table(edition_df, flag_columns=["Team"]),
    })


def edition_bowling(request):
    df = get_bowling_stats()
    years = sorted(df["Year"].unique())
    return render(request, "playerstats/edition_list.html", {
        "active": "stats", "years": years, "kind": "bowling", "kind_label": "Bowling",
    })


def edition_bowling_detail(request, year):
    df = get_bowling_stats()
    if year not in set(df["Year"].unique()):
        raise Http404("Edition not found")
    edition_df = df[df["Year"] == year]
    return render(request, "playerstats/edition_detail.html", {
        "active": "stats", "year": year, "kind": "bowling", "kind_label": "Bowling",
        "table": df_to_table(edition_df, flag_columns=["Team"]),
    })


def alltime_index(request):
    items = [(slug, r["title"], r["icon"]) for slug, r in ALLTIME_RECORDS.items()]
    return render(request, "playerstats/alltime_index.html", {"active": "stats", "items": items})


def alltime_detail(request, slug):
    if slug not in ALLTIME_RECORDS:
        raise Http404("Record not found")
    record = ALLTIME_RECORDS[slug]
    df = record["getter"]().head(40).sort_values(record["sort"], ascending=False)
    return render(request, "playerstats/alltime_detail.html", {
        "active": "stats", "title": record["title"], "table": df_to_table(df, flag_columns=["Team"]),
    })
