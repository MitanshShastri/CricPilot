"""
2027 World Cup bracket predictor — built to match ICC's revised format:

  Round 1  "Super Series" between the 3 lowest-ranked qualifiers
           (positions 12, 13, 14 by strength). Only the winner advances.
  Round 2  Two groups of 6 (the top 11 direct qualifiers + the Super
           Series winner = 12 teams). Top 3 from each group advance,
           plus the single best 4th-place finisher across both groups
           — 7 teams total move on to the Super 7.
  Round 3  Super 7 — single round robin among those 7. Top 4 advance.
  Semis    Seeded 1st vs 4th, 2nd vs 3rd (by Super 7 strength rank).
  Final    Winners of the two semifinals.

Two separate things drive this, deliberately kept apart:

- SEEDING (who's in which pool, who advances) uses a combined strength
  score (60% ICC ranking + 40% historical World Cup ELO) — a sensible
  ranking heuristic, not a claim of trained prediction.
- MATCH PREDICTIONS (who wins an actual head-to-head) use real trained
  ML models — an ensemble of Decision Tree, KNN, and Random Forest
  classifiers, plus Linear/Polynomial Regression for an estimated
  winning margin — all trained fresh on every request from the live
  match history, so results update automatically as data changes.

Everything is computed fresh on every call from live data
(core.data.get_icc_rankings, uncached, + core.elo match history), so
updating icc_rankings.csv changes every stage on the next page load.
"""
from core.data import get_icc_rankings
from core.elo import compute_elo_ratings, get_team_rating
from .qualify import get_qualified_teams
from .ml_models import train_production_models, predict_matchup_ml

ICC_WEIGHT = 0.6
ELO_WEIGHT = 0.4


def get_team_strength():
    """Combined 0-1 strength score per qualified team (see module docstring)."""
    teams = get_qualified_teams()
    rankings = get_icc_rankings()
    icc_lookup = dict(zip(rankings["Team"], rankings["Rating"]))

    elo_ratings, _ = compute_elo_ratings()

    icc_vals = {t: icc_lookup.get(t, 0) for t in teams}
    elo_vals = {t: get_team_rating(t, elo_ratings) for t in teams}

    icc_min, icc_max = min(icc_vals.values()), max(icc_vals.values())
    elo_min, elo_max = min(elo_vals.values()), max(elo_vals.values())

    strength = {}
    for t in teams:
        icc_norm = (icc_vals[t] - icc_min) / (icc_max - icc_min) if icc_max > icc_min else 0.5
        elo_norm = (elo_vals[t] - elo_min) / (elo_max - elo_min) if elo_max > elo_min else 0.5
        strength[t] = round(ICC_WEIGHT * icc_norm + ELO_WEIGHT * elo_norm, 4)
    return strength


def predict_match(team1, team2, models, elo_ratings):
    """
    Predicts a real head-to-head matchup using trained ML models
    (Decision Tree + KNN + Random Forest ensemble for win probability,
    Linear/Polynomial Regression for an estimated margin) — see
    predictions/ml_models.py. `models` and `elo_ratings` are trained/
    computed once per request and passed in here, rather than
    retraining for every single matchup on the page.
    """
    return predict_matchup_ml(team1, team2, models, elo_ratings)


def _rank(teams, strength):
    """Sorts teams strongest-first."""
    return sorted(teams, key=lambda t: -strength[t])


# ------------------------------------------------------------------
# ROUND 1 — Super Series (teams ranked 12, 13, 14)
# ------------------------------------------------------------------

def get_super_series_split(strength):
    """Top 11 by strength go direct to Round 2; bottom 3 play the Super Series."""
    ordered = _rank(strength.keys(), strength)
    return ordered[:11], ordered[11:14]


def get_super_series_winner(super_series_teams, strength):
    """
    Approximates the Super Series (a short bilateral-style series among
    3 associate-tier teams) by taking the strongest of the three —
    consistent with how every other stage here estimates standings.
    """
    return _rank(super_series_teams, strength)[0]


# ------------------------------------------------------------------
# ROUND 2 — Two groups of 6
# ------------------------------------------------------------------

def get_round2_groups(direct_teams, super_series_winner, strength):
    """
    12 teams (11 direct qualifiers + the Super Series winner) split into
    Group A / Group B via snake seeding, so both groups end up similarly
    competitive instead of one being stacked with all the strongest teams.
    """
    teams = direct_teams + [super_series_winner]
    ordered = _rank(teams, strength)

    group_a, group_b = [], []
    for i, team in enumerate(ordered):
        if i % 4 in (0, 3):
            group_a.append(team)
        else:
            group_b.append(team)
    return group_a, group_b


# ------------------------------------------------------------------
# ROUND 3 — Super 7
# ------------------------------------------------------------------

def get_super7(group_a, group_b, strength):
    """
    Top 3 from each Round 2 group advance automatically (6 teams).
    The 7th spot goes to whichever group's 4th-place team is stronger
    — matching the real rule ("next highest placed team across both
    groups").
    """
    ranked_a = _rank(group_a, strength)
    ranked_b = _rank(group_b, strength)

    top3_a, top3_b = ranked_a[:3], ranked_b[:3]
    fourth_a, fourth_b = ranked_a[3], ranked_b[3]
    best_fourth = fourth_a if strength[fourth_a] >= strength[fourth_b] else fourth_b

    return top3_a + top3_b + [best_fourth]


def get_semifinalists(super7, strength):
    """Top 4 of the Super 7 by strength (seeded 1st, 2nd, 3rd, 4th)."""
    return _rank(super7, strength)[:4]


# ------------------------------------------------------------------
# FULL BRACKET
# ------------------------------------------------------------------

def simulate_bracket():
    strength = get_team_strength()
    models = train_production_models()
    elo_ratings, _ = compute_elo_ratings()

    direct_teams, super_series_teams = get_super_series_split(strength)
    super_series_winner = get_super_series_winner(super_series_teams, strength)

    group_a, group_b = get_round2_groups(direct_teams, super_series_winner, strength)
    super7 = get_super7(group_a, group_b, strength)
    semifinalists = get_semifinalists(super7, strength)

    # Standard seeding: 1st vs 4th, 2nd vs 3rd.
    sf1 = predict_match(semifinalists[0], semifinalists[3], models, elo_ratings)
    sf2 = predict_match(semifinalists[1], semifinalists[2], models, elo_ratings)
    final = predict_match(sf1["winner"], sf2["winner"], models, elo_ratings)

    return {
        "strength": strength,
        "models": models,
        "elo_ratings": elo_ratings,
        "direct_teams": direct_teams,
        "super_series_teams": super_series_teams,
        "super_series_winner": super_series_winner,
        "group_a": group_a,
        "group_b": group_b,
        "super7": super7,
        "semifinalists": semifinalists,
        "sf1": sf1,
        "sf2": sf2,
        "final": final,
    }
