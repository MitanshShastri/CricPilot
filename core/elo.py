"""
ELO rating system for World Cup teams, computed from match history.

- Every team starts at 1500 the first time they appear.
- K=32 controls how fast ratings move per match.
- Abandoned / No Result matches don't update ratings (no real outcome).
- Tied matches count as a 0.5/0.5 draw for both teams.
- Brand-new teams (e.g. a 2027 qualifier not in our historical data)
  get a tier-based default rating instead of the global average —
  the average of the current bottom 5 teams, since an unproven team
  is more realistically compared to the weakest existing teams than
  to the pool as a whole.
"""
import pandas as pd
from core.data import get_matches

K = 32
INITIAL_RATING = 1500.0
NON_RESULTS = {"MATCH ABANDONED", "NO RESULT"}
TIE_RESULTS = {"MATCH TIED"}


def _expected_score(rating_a, rating_b):
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))


def compute_elo_ratings():
    """
    Returns:
        ratings: dict {team: final_rating}
        history: list of dicts, one row per match, with pre-match ratings
                 and the resulting post-match ratings (useful for charts
                 or debugging / showing rating movement over time).
    """
    df = get_matches().copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    ratings = {}
    history = []

    for _, row in df.iterrows():
        team_a, team_b = row["Team1"], row["Team2"]
        winner = str(row["Winningteam"]).strip().upper()

        rating_a = ratings.get(team_a, INITIAL_RATING)
        rating_b = ratings.get(team_b, INITIAL_RATING)

        expected_a = _expected_score(rating_a, rating_b)
        expected_b = 1 - expected_a

        if winner in NON_RESULTS:
            # No real outcome — don't update ratings, just ensure both
            # teams are registered in the dict so later lookups work.
            ratings.setdefault(team_a, INITIAL_RATING)
            ratings.setdefault(team_b, INITIAL_RATING)
            continue

        if winner in TIE_RESULTS:
            score_a, score_b = 0.5, 0.5
        elif winner == team_a.strip().upper():
            score_a, score_b = 1.0, 0.0
        elif winner == team_b.strip().upper():
            score_a, score_b = 0.0, 1.0
        else:
            # Winner string doesn't match either team name — skip safely
            # rather than silently corrupting ratings.
            continue

        new_rating_a = rating_a + K * (score_a - expected_a)
        new_rating_b = rating_b + K * (score_b - expected_b)

        ratings[team_a] = new_rating_a
        ratings[team_b] = new_rating_b

        history.append({
            "Date": row["Date"], "Year": row["Year"],
            "Team1": team_a, "Team2": team_b,
            "Rating1_Before": round(rating_a, 1), "Rating2_Before": round(rating_b, 1),
            "Rating1_After": round(new_rating_a, 1), "Rating2_After": round(new_rating_b, 1),
            "Winner": winner,
        })

    return ratings, history


def get_tier_default_rating(ratings, tier_size=5):
    """
    Default starting rating for a team with zero World Cup history
    (e.g. a new team qualifying via the 2027 Qualifier). Uses the
    average rating of the current bottom N teams rather than the
    global average, since an unproven team is more realistically
    compared to the weakest existing teams.
    """
    sorted_ratings = sorted(ratings.values())
    bottom = sorted_ratings[:tier_size] if len(sorted_ratings) >= tier_size else sorted_ratings
    return sum(bottom) / len(bottom) if bottom else INITIAL_RATING


def get_team_rating(team, ratings):
    """Safe lookup: known team -> its rating; unseen team -> tier default."""
    if team in ratings:
        return ratings[team]
    return get_tier_default_rating(ratings)


def get_last_appearance_years():
    """Maps each team -> the numeric year of their most recent WC appearance."""
    df = get_matches().copy()
    df["YearNum"] = df["Year"].str.extract(r"(\d{4})").astype(int)
    team_years = {}
    for _, row in df.iterrows():
        for team in (row["Team1"], row["Team2"]):
            team_years[team] = max(team_years.get(team, 0), row["YearNum"])
    return team_years


def get_active_teams(ratings, cutoff_year=2011):
    """
    Teams eligible for qualification prediction — excludes historically
    defunct/inactive teams (e.g. East Africa, last played 1975; Bermuda,
    last played 2007) whose ELO rating never got a chance to decay since
    they simply haven't played any matches to lose points in. Plain ELO
    only updates on actual results, so an inactive team's rating stays
    frozen rather than reflecting that they're no longer competitive.
    """
    last_seen = get_last_appearance_years()
    return {t: r for t, r in ratings.items() if last_seen.get(t, 0) >= cutoff_year}
