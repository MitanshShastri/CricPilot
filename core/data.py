"""
Central place that loads all the CSV datasets the original Streamlit
app used. Every app (dataset, playerstats, graphs, predictions) pulls
its data from here instead of calling pd.read_csv directly, so the
files are only read once per process (Django's dev server keeps this
module cached across requests).
"""
from functools import lru_cache
import pandas as pd
from django.conf import settings


@lru_cache(maxsize=1)
def get_matches():
    """The main ICC Cricket World Cup match-by-match dataset."""
    return pd.read_csv(settings.DATA_DIR / "wc_matches.csv")


@lru_cache(maxsize=1)
def get_batting_stats():
    """Edition-wise batting stats."""
    return pd.read_csv(settings.DATA_DIR / "batting_stats.csv")


@lru_cache(maxsize=1)
def get_bowling_stats():
    """Edition-wise bowling stats."""
    return pd.read_csv(settings.DATA_DIR / "bowling_stats.csv")


@lru_cache(maxsize=1)
def get_alltime_runs():
    return pd.read_csv(settings.DATA_DIR / "all_time_batting.csv")


@lru_cache(maxsize=1)
def get_alltime_wickets():
    return pd.read_csv(settings.DATA_DIR / "all_time_bowling.csv")


@lru_cache(maxsize=1)
def get_alltime_keepers():
    return pd.read_csv(settings.DATA_DIR / "keepers.csv")


@lru_cache(maxsize=1)
def get_alltime_fielders():
    return pd.read_csv(settings.DATA_DIR / "fielders.csv")


@lru_cache(maxsize=1)
def get_alltime_matches():
    return pd.read_csv(settings.DATA_DIR / "matches.csv")


def get_icc_rankings():
    """
    ICC Men's ODI Team Rankings. Deliberately NOT cached (unlike the
    other loaders above) — this file is expected to be replaced
    periodically as real ICC rankings update, and every request should
    read whatever is currently on disk rather than a stale in-memory
    copy from server startup. The file is tiny (20 rows), so re-reading
    it every request has no meaningful performance cost.
    """
    return pd.read_csv(settings.DATA_DIR / "icc_rankings.csv")


def get_league2_points():
    """
    ICC Cricket World Cup League 2 standings — also uncached for the
    same "live update" reason as get_icc_rankings() above.

    NOTE: the source CSV's POINTS and NRR column headers are swapped
    (POINTS holds decimal values like +0.693, which is actually NRR;
    NRR holds whole numbers like 43, which is actually POINTS). This
    is corrected here so downstream code can trust the column names.
    """
    df = pd.read_csv(settings.DATA_DIR / "league2_points.csv")
    df = df.rename(columns={"POINTS": "NRR", "NRR": "POINTS"})
    return df


def get_moments():
    """
    World Cup Moments — a curated photo gallery. Uncached like the ICC
    rankings loader above, so adding a new row (and dropping the matching
    photo into static/moments/) shows up immediately, no restart needed.
    Add as many rows as you like — this isn't limited to any fixed list.
    """
    return pd.read_csv(settings.DATA_DIR / "moments.csv")


def get_dataset_registry():
    """
    Maps a URL-safe slug -> (display name, dataframe).
    Used by the Summary pages to list every dataset generically,
    same role the `datasets = {...}` dict played in the Streamlit app.
    """
    return {
        "matches": ("Match Dataset", get_matches()),
        "batting": ("Batting Dataset", get_batting_stats()),
        "bowling": ("Bowling Dataset", get_bowling_stats()),
        "alltime-batting": ("All Time Batting", get_alltime_runs()),
        "alltime-bowling": ("All Time Bowling", get_alltime_wickets()),
        "keepers": ("Wicket Keepers", get_alltime_keepers()),
        "fielders": ("Fielders", get_alltime_fielders()),
        "player-matches": ("Player Matches", get_alltime_matches()),
    }