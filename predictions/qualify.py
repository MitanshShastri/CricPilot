"""
Single source of truth for "who are the 14 predicted 2027 qualifiers".
Used by both the Qualifiers page and the bracket predictor, so the two
pages can never disagree with each other.

Both source CSVs (icc_rankings.csv, league2_points.csv) are read fresh
on every call via core.data's uncached loaders — nothing here is
hardcoded or cached, so replacing either CSV changes qualification
(and everything downstream: pools, Super Six, semis, final) on the
very next page load.
"""
from core.data import get_icc_rankings, get_league2_points

HOSTS_2027 = ["SOUTH AFRICA", "ZIMBABWE"]
TOTAL_TEAMS_2027 = 14


def get_qualified_teams_detailed():
    """Returns a list of dicts: Team, Qualification Route, Detail."""
    rankings = get_icc_rankings()
    league2 = get_league2_points()

    rankings_pool = rankings[~rankings["Team"].isin(HOSTS_2027)].sort_values("Rank")
    top8_rankings = rankings_pool.head(8)

    league2_sorted = league2.sort_values("POINTS", ascending=False)
    top4_league2 = league2_sorted.head(4)

    rows = [{"Team": t, "Qualification Route": "Host (Auto-Qualified)", "Detail": "—"} for t in HOSTS_2027]
    rows += [
        {"Team": r["Team"], "Qualification Route": "ICC Rankings (Top 8)", "Detail": f"Rank #{r['Rank']} · {r['Rating']} pts"}
        for _, r in top8_rankings.iterrows()
    ]
    rows += [
        {"Team": r["TEAM"], "Qualification Route": "World Cup League 2 (Top 4)", "Detail": f"{r['POINTS']} pts · NRR {r['NRR']}"}
        for _, r in top4_league2.iterrows()
    ]
    return rows


def get_qualified_teams():
    """Plain list of the 14 qualified team names."""
    return [row["Team"] for row in get_qualified_teams_detailed()]
