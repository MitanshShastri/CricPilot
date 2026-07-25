import pandas as pd
from io import StringIO
from PIL import Image
from django.shortcuts import render, redirect
from django.http import Http404
from django.urls import reverse
from django.conf import settings
from core.data import get_matches, get_dataset_registry, get_moments
from core.utils import df_to_table


# ---------------------------------------------------------------
# World Cup Archives  (matches / teams / venues / editions)
# ---------------------------------------------------------------

def _edition_final(edition_df):
    """
    Given all matches from a single edition, returns the row for that
    edition's final (falls back to the last match played in that
    edition if no row is explicitly tagged 'Final' — matches how the
    2019 final, decided by boundary count, is recorded).
    """
    final = edition_df[edition_df["Matchno"].astype(str).str.contains("Final", case=False, na=False)]
    if len(final) == 0:
        final = edition_df.sort_values("Date").tail(1)
    return final.sort_values("Date").iloc[-1]


def get_champions_gallery():
    """
    Derives the champion of every World Cup edition from the actual
    final match in the data.
    """
    df = get_matches().copy()
    df["YearNum"] = df["Year"].str.extract(r"(\d{4})").astype(int)
    df["Date"] = pd.to_datetime(df["Date"])

    champions = []
    for year in sorted(df["YearNum"].unique()):
        edition = df[df["YearNum"] == year]
        row = _edition_final(edition)
        runner_up = row["Team1"] if row["Winningteam"] == row["Team2"] else row["Team2"]
        champions.append({
            "year": year,
            "year_label": row["Year"],
            "champion": row["Winningteam"],
            "runner_up": runner_up,
            "by": row["By"],
            "venue": row["Venue"],
        })
    return champions


def overview(request):
    df = get_matches().copy()
    matches = len(df)
    teams = len(pd.unique(df[["Team1", "Team2"]].values.ravel()))
    venues = df["Venue"].nunique()
    editions = df["Year"].nunique()

    context = {
        "active": "dataset",
        "matches": matches,
        "teams": teams,
        "venues": venues,
        "editions": editions,
        "champions": get_champions_gallery(),
    }
    return render(request, "dataset/overview.html", context)


def champion_run(request, year):
    """
    A champion's road to the title within one specific edition — only
    the matches that team played in that year, not the full edition.
    """
    df = get_matches().copy()
    if year not in set(df["Year"].unique()):
        raise Http404("Edition not found")

    edition_df = df[df["Year"] == year].copy()
    edition_df["Date"] = pd.to_datetime(edition_df["Date"])
    final_row = _edition_final(edition_df)

    champion = final_row["Winningteam"]
    runner_up = final_row["Team1"] if champion == final_row["Team2"] else final_row["Team2"]

    champion_df = edition_df[
        (edition_df["Team1"] == champion) | (edition_df["Team2"] == champion)
    ].sort_values("Date")

    context = {
        "active": "dataset",
        "year": year,
        "champion": champion,
        "runner_up": runner_up,
        "venue": final_row["Venue"],
        "by": final_row["By"],
        "table": df_to_table(champion_df, flag_columns=["Team1", "Team2"]),
    }
    return render(request, "dataset/champion_run.html", context)


def matches_view(request):
    df = get_matches().copy()
    search = request.GET.get("q", "").strip()

    if search:
        df = df[
            df["Team1"].str.contains(search, case=False, na=False)
            | df["Team2"].str.contains(search, case=False, na=False)
        ]

    context = {
        "active": "dataset",
        "search": search,
        "table": df_to_table(df, flag_columns=["Team1", "Team2"]),
    }
    return render(request, "dataset/matches.html", context)


def teams_view(request):
    df = get_matches()
    all_teams = sorted(pd.unique(df[["Team1", "Team2"]].values.ravel()))
    context = {"active": "dataset", "teams": all_teams}
    return render(request, "dataset/teams.html", context)


def team_detail(request, team):
    df = get_matches()
    all_teams = set(pd.unique(df[["Team1", "Team2"]].values.ravel()))
    if team not in all_teams:
        raise Http404("Team not found")

    team_df = df[(df["Team1"] == team) | (df["Team2"] == team)]
    context = {
        "active": "dataset",
        "team": team,
        "table": df_to_table(team_df, flag_columns=["Team1", "Team2"]),
    }
    return render(request, "dataset/team_detail.html", context)


def venues_view(request):
    df = get_matches()
    search = request.GET.get("q", "").strip()
    all_venues = sorted(df["Venue"].dropna().unique())

    if search:
        all_venues = [v for v in all_venues if search.lower() in v.lower()]

    context = {"active": "dataset", "venues": all_venues, "search": search}
    return render(request, "dataset/venues.html", context)


def venue_detail(request, venue):
    df = get_matches()
    if venue not in set(df["Venue"].dropna().unique()):
        raise Http404("Venue not found")

    venue_df = df[df["Venue"] == venue]
    context = {
        "active": "dataset",
        "venue": venue,
        "table": df_to_table(venue_df, flag_columns=["Team1", "Team2"]),
    }
    return render(request, "dataset/venue_detail.html", context)


def editions_view(request):
    df = get_matches()
    all_editions = sorted(df["Year"].unique())
    context = {"active": "dataset", "editions": all_editions}
    return render(request, "dataset/editions.html", context)


def edition_detail(request, year):
    df = get_matches()
    if year not in set(df["Year"].unique()):
        raise Http404("Edition not found")

    edition_df = df[df["Year"] == year]
    context = {
        "active": "dataset",
        "year": year,
        "table": df_to_table(edition_df, flag_columns=["Team1", "Team2"]),
    }
    return render(request, "dataset/edition_detail.html", context)


# ---------------------------------------------------------------
# Data Center  (dataset summary / EDA)
# ---------------------------------------------------------------

def summary_index(request):
    registry = get_dataset_registry()
    items = [(slug, name) for slug, (name, _df) in registry.items()]
    context = {"active": "summary", "items": items}
    return render(request, "dataset/summary_index.html", context)


def summary_detail(request, slug):
    registry = get_dataset_registry()
    if slug not in registry:
        raise Http404("Dataset not found")

    name, data = registry[slug]

    dtype_df = data.dtypes.reset_index()
    dtype_df.columns = ["Column", "Datatype"]

    missing = data.isnull().sum().reset_index()
    missing.columns = ["Column", "Missing Values"]

    unique = data.nunique().reset_index()
    unique.columns = ["Column", "Unique Values"]

    memory_kb = round(data.memory_usage(deep=True).sum() / 1024, 2)

    context = {
        "active": "summary",
        "slug": slug,
        "name": name,
        "rows": data.shape[0],
        "cols": data.shape[1],
        "missing_total": int(data.isnull().sum().sum()),
        "memory_kb": memory_kb,
        "preview": df_to_table(data, max_rows=15),
        "dtypes": df_to_table(dtype_df),
        "describe": df_to_table(data.describe(include="all").reset_index()),
        "missing": df_to_table(missing),
        "unique": df_to_table(unique),
    }
    return render(request, "dataset/summary_detail.html", context)


# ---------------------------------------------------------------
# World Cup Moments
# ---------------------------------------------------------------

def _photo_fit_mode(image_path):
    """
    Portrait photos squeezed into a short, wide banner box lose either
    the top or bottom no matter how the crop is positioned — there just
    isn't enough vertical room to show a full-body celebration shot
    cropped that way. Landscape/wide photos fit the box shape naturally
    and can safely crop-to-fill. So: portrait -> show the full photo,
    letterboxed; landscape -> crop-to-fill as before.
    """
    try:
        with Image.open(image_path) as img:
            w, h = img.size
        return "contain" if h > w else "cover"
    except Exception:
        return "cover"


def moments_index(request):
    df = get_moments().copy()
    df["_sort_year"] = df["Year"].astype(str).str.extract(r"(\d{4})").astype(int)
    df = df.sort_values("_sort_year", kind="stable")
    moments = []
    for _, row in df.iterrows():
        image_path = settings.BASE_DIR / "static" / "moments" / str(row["Image"])
        has_photo = image_path.exists()
        moments.append({
            "slug": row["Slug"], "title": row["Title"], "year": row["Year"],
            "teams": row["Teams"], "summary": row["Summary"],
            "image": row["Image"], "has_photo": has_photo,
            "fit": _photo_fit_mode(image_path) if has_photo else "cover",
            "focus": row["Focus"] if pd.notna(row.get("Focus")) else "center",
        })
    context = {"active": "dataset", "moments": moments}
    return render(request, "dataset/moments_index.html", context)


def moment_detail(request, slug):
    df = get_moments().copy()
    df["_sort_year"] = df["Year"].astype(str).str.extract(r"(\d{4})").astype(int)
    df = df.sort_values("_sort_year", kind="stable").reset_index(drop=True)

    match_idx = df.index[df["Slug"] == slug]
    if len(match_idx) == 0:
        raise Http404("Moment not found")
    idx = match_idx[0]
    row = df.iloc[idx]

    prev_slug = df.iloc[idx - 1]["Slug"] if idx > 0 else None
    next_slug = df.iloc[idx + 1]["Slug"] if idx < len(df) - 1 else None

    image_path = settings.BASE_DIR / "static" / "moments" / str(row["Image"])
    has_photo = image_path.exists()
    moment = {
        "slug": row["Slug"], "title": row["Title"], "year": row["Year"],
        "teams": row["Teams"], "summary": row["Summary"], "caption": row["Caption"],
        "image": row["Image"], "has_photo": has_photo,
        "fit": _photo_fit_mode(image_path) if has_photo else "cover",
        "focus": row["Focus"] if pd.notna(row.get("Focus")) else "center",
        "prev_slug": prev_slug, "next_slug": next_slug,
    }
    context = {"active": "dataset", "moment": moment}
    return render(request, "dataset/moment_detail.html", context)


# ---------------------------------------------------------------
# Custom CSV Analyzer — upload any CSV, get its EDA summary
# ---------------------------------------------------------------

# Column names seen across the real cricket datasets this app ships
# with — used as a heuristic to check an uploaded file is plausibly
# cricket-related before generating a summary for it.
KNOWN_CRICKET_COLUMNS = {
    "player", "team", "team1", "team2", "span", "matches", "innings", "runs",
    "wickets", "average", "strike rate", "highest score", "100s", "50s", "4s",
    "6s", "year", "venue", "city", "date", "tosswinner", "tossdecision",
    "winningteam", "by", "matchno", "catches", "stumpings", "dismissed",
    "economy", "economy rate", "bbi", "overs", "maidens", "balls", "rank",
    "rating", "played", "won", "lost", "points", "nrr", "innings", "no",
}


def _looks_like_cricket_data(columns):
    """
    Heuristic check: does at least a reasonable share of this file's
    column names overlap with columns seen across our real cricket
    datasets? Doesn't require an exact schema match (a brand new
    cricket CSV won't have identical columns to ours), just enough
    overlap to be confident it's plausibly cricket-related data
    rather than something completely unrelated.
    """
    normalized = {str(c).strip().lower() for c in columns}
    overlap = normalized & KNOWN_CRICKET_COLUMNS
    return len(overlap) >= 2  # at least 2 recognizable cricket-ish columns


def csv_upload(request):
    error = None

    if request.method == "POST" and request.FILES.get("csv_file"):
        uploaded = request.FILES["csv_file"]

        if not uploaded.name.lower().endswith(".csv"):
            error = f'"{uploaded.name}" isn\'t a CSV file. Please upload a .csv file.'
        elif uploaded.size > 5 * 1024 * 1024:
            error = "That file is too large (max 5MB for this tool)."
        else:
            # Read the raw bytes ONCE — pandas and the session storage
            # both need the content, and re-reading the uploaded file
            # object a second time after pandas has consumed it would
            # return an empty string (cursor already at EOF).
            raw_text = uploaded.read().decode("utf-8", errors="replace")
            try:
                df = pd.read_csv(StringIO(raw_text))
            except Exception:
                error = "Couldn't read that file as a CSV — it may be corrupted or in the wrong format."
            else:
                if df.empty or len(df.columns) == 0:
                    error = "That CSV appears to be empty."
                elif not _looks_like_cricket_data(df.columns):
                    error = (
                        f'"{uploaded.name}" doesn\'t look like a cricket-related dataset '
                        f"(no recognizable columns like Player, Team, Runs, Wickets, Venue, etc.). "
                        f"Please upload a cricket dataset CSV."
                    )
                else:
                    # Store the raw CSV text in the session so the next
                    # request (Generate Summary) can read it back —
                    # avoids writing uploaded files to disk. Deliberately
                    # NOT auto-redirecting to the summary — the user
                    # gets a separate "Generate Data Summary" button.
                    request.session["custom_csv_text"] = raw_text
                    request.session["custom_csv_name"] = uploaded.name

    context = {
        "active": "summary",
        "error": error,
        "has_file": bool(request.session.get("custom_csv_text")),
        "filename": request.session.get("custom_csv_name"),
    }
    return render(request, "dataset/csv_upload.html", context)


def csv_summary(request):
    csv_text = request.session.get("custom_csv_text")
    if not csv_text:
        return redirect("dataset:csv_upload")

    df = pd.read_csv(StringIO(csv_text))

    dtype_df = df.dtypes.reset_index()
    dtype_df.columns = ["Column", "Datatype"]

    missing = df.isnull().sum().reset_index()
    missing.columns = ["Column", "Missing Values"]

    unique = df.nunique().reset_index()
    unique.columns = ["Column", "Unique Values"]

    memory_kb = round(df.memory_usage(deep=True).sum() / 1024, 2)

    context = {
        "active": "summary",
        "filename": request.session.get("custom_csv_name"),
        "rows": df.shape[0],
        "cols": df.shape[1],
        "missing_total": int(df.isnull().sum().sum()),
        "memory_kb": memory_kb,
        "dtypes": df_to_table(dtype_df),
        "describe": df_to_table(df.describe(include="all").reset_index()),
        "missing": df_to_table(missing),
        "unique": df_to_table(unique),
    }
    return render(request, "dataset/csv_summary.html", context)


def csv_clear(request):
    request.session.pop("custom_csv_text", None)
    request.session.pop("custom_csv_name", None)
    return redirect("dataset:csv_upload")
