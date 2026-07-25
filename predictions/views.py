import pandas as pd
from django.shortcuts import render
from core.data import get_matches
from core.utils import df_to_table
from core.elo import compute_elo_ratings
from .qualify import get_qualified_teams_detailed, HOSTS_2027, TOTAL_TEAMS_2027
from .bracket import predict_match, simulate_bracket


def index(request):
    df = get_matches()
    teams = sorted(set(df["Team1"]).union(set(df["Team2"])))

    team_kpi = []
    for team in teams:
        matches_played = len(df[(df["Team1"] == team) | (df["Team2"] == team)])
        matches_won = len(df[df["Winningteam"] == team])
        matches_lost = matches_played - matches_won
        win_percentage = round((matches_won / matches_played) * 100, 2) if matches_played > 0 else 0
        appearances = df[(df["Team1"] == team) | (df["Team2"] == team)]["Year"].nunique()
        last_wc = df[(df["Team1"] == team) | (df["Team2"] == team)]["Year"].max()

        team_kpi.append({
            "Team": team,
            "Matches Played": matches_played,
            "Matches Won": matches_won,
            "Matches Lost": matches_lost,
            "Win %": win_percentage,
            "World Cup Appearances": appearances,
            "Last World Cup": last_wc,
        })

    team_kpi_df = pd.DataFrame(team_kpi).sort_values(by="Win %", ascending=False).reset_index(drop=True)
    top_team = team_kpi_df.iloc[0]

    context = {
        "active": "prediction",
        "teams_evaluated": len(team_kpi_df),
        "top_team": top_team["Team"],
        "top_win_pct": top_team["Win %"],
        "table": df_to_table(team_kpi_df, flag_columns=["Team"]),
    }
    return render(request, "predictions/index.html", context)


def elo_ratings(request):
    ratings, _ = compute_elo_ratings()
    rating_df = pd.DataFrame(
        [{"Rank": 0, "Team": t, "ELO Rating": round(r, 1)} for t, r in ratings.items()]
    ).sort_values("ELO Rating", ascending=False).reset_index(drop=True)
    rating_df["Rank"] = rating_df.index + 1

    context = {
        "active": "prediction",
        "top_team": rating_df.iloc[0]["Team"],
        "top_rating": rating_df.iloc[0]["ELO Rating"],
        "team_count": len(rating_df),
        "table": df_to_table(rating_df, flag_columns=["Team"]),
    }
    return render(request, "predictions/elo_ratings.html", context)


def qualifiers(request):
    rows = get_qualified_teams_detailed()
    qualifier_df = pd.DataFrame(rows)

    context = {
        "active": "prediction",
        "total_teams": TOTAL_TEAMS_2027,
        "host_count": len(HOSTS_2027),
        "rankings_count": sum(1 for r in rows if r["Qualification Route"] == "ICC Rankings (Top 8)"),
        "league2_count": sum(1 for r in rows if r["Qualification Route"] == "World Cup League 2 (Top 4)"),
        "table": df_to_table(qualifier_df, flag_columns=["Team"]),
    }
    return render(request, "predictions/qualifiers.html", context)


def bracket(request):
    result = simulate_bracket()
    strength = result["strength"]
    models = result["models"]
    elo_ratings = result["elo_ratings"]
    super_series_teams = result["super_series_teams"]
    group_a, group_b = result["group_a"], result["group_b"]
    super7 = result["super7"]

    def ranked_table(teams):
        rows = sorted(
            [{"Team": t, "Strength Score": strength[t]} for t in teams],
            key=lambda r: -r["Strength Score"],
        )
        return df_to_table(pd.DataFrame(rows), flag_columns=["Team"])

    # Super Series predictor — any 2 of the 3 associate-tier teams.
    ss_prediction = None
    ssteam1 = request.GET.get("ssteam1")
    ssteam2 = request.GET.get("ssteam2")
    if ssteam1 and ssteam2 and ssteam1 != ssteam2 and ssteam1 in super_series_teams and ssteam2 in super_series_teams:
        ss_prediction = predict_match(ssteam1, ssteam2, models, elo_ratings)

    # Round 2 group predictor — scoped to Group A or Group B (6 teams each).
    group_prediction = None
    gpool = request.GET.get("gpool", "A")
    gteam1 = request.GET.get("gteam1")
    gteam2 = request.GET.get("gteam2")
    pool_for_predictor = group_a if gpool == "A" else group_b
    if gteam1 and gteam2 and gteam1 != gteam2 and gteam1 in pool_for_predictor and gteam2 in pool_for_predictor:
        group_prediction = predict_match(gteam1, gteam2, models, elo_ratings)

    # Super 7 predictor.
    s7_prediction = None
    steam1 = request.GET.get("steam1")
    steam2 = request.GET.get("steam2")
    if steam1 and steam2 and steam1 != steam2 and steam1 in super7 and steam2 in super7:
        s7_prediction = predict_match(steam1, steam2, models, elo_ratings)

    context = {
        "active": "prediction",
        "super_series_teams": super_series_teams,
        "super_series_table": ranked_table(super_series_teams),
        "super_series_winner": result["super_series_winner"],
        "ss_prediction": ss_prediction,
        "ssteam1": ssteam1,
        "ssteam2": ssteam2,
        "group_a": group_a,
        "group_b": group_b,
        "group_a_table": ranked_table(group_a),
        "group_b_table": ranked_table(group_b),
        "gpool": gpool,
        "group_prediction": group_prediction,
        "gteam1": gteam1,
        "gteam2": gteam2,
        "super7": super7,
        "super7_table": ranked_table(super7),
        "s7_prediction": s7_prediction,
        "steam1": steam1,
        "steam2": steam2,
        "semifinalists": result["semifinalists"],
        "sf1": result["sf1"],
        "sf2": result["sf2"],
        "final": result["final"],
    }
    return render(request, "predictions/bracket.html", context)
