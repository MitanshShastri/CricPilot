"""
All Plotly chart builders ported from the original Streamlit app's
Graphs page. Each function returns a dict: {"fig": <plotly Figure>,
"callout": {"label", "value", "delta"} or None}.

Charts are grouped into CATEGORIES, matching the original sidebar
menu structure: Match / Team / Venue / Toss / Player analysis.
"""
import pandas as pd
import plotly.express as px

from core.data import (
    get_matches,
    get_batting_stats,
    get_bowling_stats,
    get_alltime_runs,
    get_alltime_wickets,
    get_alltime_matches,
)

TEAM_COLORS = {
    "Australia": "#FFD700", "India": "#1E90FF", "England": "#0033A0",
    "Pakistan": "#006600", "New Zealand": "#000000", "South Africa": "#00843D",
    "Sri Lanka": "#003DA5", "West Indies": "#7B3F00", "Bangladesh": "#006A4E",
    "Afghanistan": "#D32011", "Zimbabwe": "#EAAA00", "Ireland": "#169B62",
}

NON_RESULTS = {"MATCH ABANDONED", "NO RESULT"}
TIE_RESULTS = {"MATCH TIED"}


def _dark(fig, **kwargs):
    fig.update_layout(template="plotly_dark", title_x=0.5, **kwargs)

    # Charts built with color=<same column as the category axis> end up as
    # one bar per trace. Plotly's grouped bar mode reserves offset space
    # for every trace at every x position by default, which makes each
    # bar render much thinner than it should. Since these traces never
    # actually share a category, collapsing them onto one offsetgroup
    # gives every bar the full-width slot it's meant to have.
    def _len(arr):
        return 0 if arr is None else len(arr)

    bar_traces = [t for t in fig.data if t.type == "bar"]
    if len(bar_traces) > 1 and all(
        _len(t.x) == 1 and _len(t.y) == 1 for t in bar_traces
    ):
        for t in bar_traces:
            t.offsetgroup = "shared"
            t.alignmentgroup = "shared"
        fig.update_layout(bargap=0.15)

    return fig


def _leaderboard(df, column, title, color_scale="Turbo", top=10, x_title=None):
    """Shared builder for the ~10 'Top N players by <stat>' horizontal bar
    charts under Player Analysis — they were all near-identical in the
    original Streamlit code."""
    top_df = df.sort_values(by=column, ascending=False).head(top)
    fig = px.bar(
        top_df, x=column, y="Player", orientation="h", text=column,
        color=column, color_continuous_scale=color_scale, title=title,
    )
    fig.update_traces(
        textposition="outside", marker_line_color="white", marker_line_width=1.5,
        customdata=top_df[["Team", "Matches"]],
        hovertemplate="<b>%{x}</b><br>Team: %{customdata[0]}<br>Matches: %{customdata[1]}<extra></extra>",
    )
    _dark(
        fig, height=700, xaxis_title=x_title or column, yaxis_title="Player",
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False,
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A", font=dict(size=14),
    )
    top_row = top_df.iloc[0]
    return {
        "fig": fig,
        "callout": {"label": f"Top by {column}", "value": top_row["Player"], "delta": f"{top_row[column]} {column}"},
    }


# ------------------------------------------------------------------
# MATCH ANALYSIS
# ------------------------------------------------------------------

def match_per_edition():
    df = get_matches()
    data = df.groupby("Year").size().reset_index(name="Matches")
    fig = px.bar(data, x="Year", y="Matches", text="Matches", color="Year",
                 title="ICC World Cup Matches Per Edition")
    fig.update_traces(textposition="outside")
    _dark(fig, height=600, xaxis_title="World Cup Edition", yaxis_title="Number of Matches", showlegend=False)
    return {"fig": fig, "callout": None}


def match_results():
    df = get_matches().copy()
    df["By"] = df["By"].astype(str).str.lower()

    def categorize(x):
        if "run" in x:
            return "Won by Runs"
        if "wicket" in x:
            return "Won by Wickets"
        if "tie" in x:
            return "Tie"
        if "no result" in x or "nr" in x:
            return "No Result"
        return "Other"

    df["ResultType"] = df["By"].apply(categorize)
    counts = df["ResultType"].value_counts().reset_index()
    counts.columns = ["Result", "Count"]
    fig = px.bar(
        counts, x="Result", y="Count", text="Count", title="ICC World Cup Match Results Breakdown",
        color="Result",
        color_discrete_map={"Won by Runs": "#38BDF8", "Won by Wickets": "#22C55E",
                             "Tie": "#F59E0B", "No Result": "#EF4444", "Other": "#A78BFA"},
    )
    fig.update_traces(textposition="outside")
    _dark(fig, height=550, xaxis_title="Result Type", yaxis_title="Number of Matches", showlegend=False)
    return {"fig": fig, "callout": None}


def innings_wins():
    df = get_matches().copy()
    df["By"] = df["By"].astype(str).str.lower()

    def itype(x):
        if "run" in x:
            return "1st Innings Win (Defending)"
        if "wicket" in x:
            return "2nd Innings Win (Chasing)"
        return "Other"

    df["WinType"] = df["By"].apply(itype)
    counts = df["WinType"].value_counts().reset_index()
    counts.columns = ["Type", "Count"]
    fig = px.pie(
        counts, names="Type", values="Count", title="1st vs 2nd Innings Wins",
        color_discrete_map={"1st Innings Win (Defending)": "#38BDF8",
                             "2nd Innings Win (Chasing)": "#22C55E", "Other": "#F59E0B"},
    )
    _dark(fig)
    return {"fig": fig, "callout": None}


def margin_analysis():
    """
    Average winning margin per World Cup edition, as a line chart.
    Runs-margin and wickets-margin are different units (you can't
    average "50 runs" with "6 wickets" into one number), so this
    plots them as two separate lines rather than forcing a single
    misleading average. Non-numeric results (ties, no-result,
    abandoned, D/L-adjusted notes, "Boundary Count" from the 2019
    Super Over final, etc.) are safely excluded rather than guessed at.
    """
    df = get_matches().copy()
    df["By"] = df["By"].astype(str)
    df["YearNum"] = df["Year"].str.extract(r"(\d{4})").astype(int)

    runs_df = df[df["By"].str.contains("run", case=False, na=False)].copy()
    runs_df["Margin"] = runs_df["By"].str.extract(r"(\d+)").astype(float)
    runs_avg = runs_df.groupby("YearNum")["Margin"].mean().reset_index()
    runs_avg["Type"] = "Avg Margin (Runs)"

    wickets_df = df[df["By"].str.contains("wicket", case=False, na=False)].copy()
    wickets_df["Margin"] = wickets_df["By"].str.extract(r"(\d+)").astype(float)
    wickets_avg = wickets_df.groupby("YearNum")["Margin"].mean().reset_index()
    wickets_avg["Type"] = "Avg Margin (Wickets)"

    combined = pd.concat([runs_avg, wickets_avg], ignore_index=True).sort_values("YearNum")
    combined["YearLabel"] = combined["YearNum"].astype(str)

    fig = px.line(
        combined, x="YearLabel", y="Margin", color="Type", markers=True,
        title="Average Winning Margin by World Cup Edition",
        color_discrete_map={"Avg Margin (Runs)": "#38BDF8", "Avg Margin (Wickets)": "#22C55E"},
        category_orders={"YearLabel": [str(y) for y in sorted(combined["YearNum"].unique())]},
    )
    fig.update_traces(line_width=3, marker_size=8)
    _dark(
        fig, height=550, xaxis_title="World Cup Edition", yaxis_title="Average Margin",
        legend_title="",
    )
    fig.update_xaxes(type="category")
    return {"fig": fig, "callout": None}


def _biggest_wins(unit_keyword, title, x_title, color_scale):
    """
    Shared builder for the two 'Biggest Wins' leaderboards. Each bar
    is labeled with the actual matchup (Team1 vs Team2) and colored by
    margin size, with the winner shown on hover — built once and
    reused for both the runs and wickets versions since they're
    identical except for which unit of margin they filter on.
    """
    df = get_matches().copy()
    df["By"] = df["By"].astype(str)
    filtered = df[df["By"].str.contains(unit_keyword, case=False, na=False)].copy()
    filtered["Margin"] = filtered["By"].str.extract(r"(\d+)").astype(float)
    filtered = filtered.dropna(subset=["Margin"])
    # Include the year in the label — without it, two different matches
    # between the same two teams (e.g. Australia vs Netherlands played
    # in both 2007 and 2023) would share an identical label, and Plotly
    # auto-stacks bars that share a categorical y-value into one split
    # bar instead of showing them as separate rows.
    filtered["Matchup"] = filtered["Team1"] + " vs " + filtered["Team2"] + " (" + filtered["Year"] + ")"

    top10 = filtered.sort_values("Margin", ascending=False).head(10)

    fig = px.bar(
        top10, x="Margin", y="Matchup", orientation="h", text="Margin", color="Margin",
        color_continuous_scale=color_scale, title=title,
    )
    fig.update_traces(
        textposition="outside", marker_line_color="white", marker_line_width=1.5,
        customdata=top10[["Winningteam", "Year"]],
        hovertemplate="<b>%{y}</b><br>Margin: %{x}<br>Winner: %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
    )
    _dark(
        fig, height=650, xaxis_title=x_title, yaxis_title="",
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False, font=dict(size=13),
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
    )
    top_row = top10.iloc[0]
    return {
        "fig": fig,
        "callout": {"label": "Biggest win", "value": top_row["Winningteam"], "delta": f"{top_row['Matchup']} · {int(top_row['Margin'])}"},
    }


def biggest_wins_runs():
    return _biggest_wins("run", "Biggest Wins by Runs — Top 10", "Winning Margin (Runs)", "Blues")


def biggest_wins_wickets():
    return _biggest_wins("wicket", "Biggest Wins by Wickets — Top 10", "Winning Margin (Wickets)", "Greens")


# ------------------------------------------------------------------
# TEAM ANALYSIS
# ------------------------------------------------------------------

def team_most_matches():
    df = get_matches()
    team1, team2 = df["Team1"].value_counts(), df["Team2"].value_counts()
    total = team1.add(team2, fill_value=0).sort_values(ascending=False).head(10)
    match_df = total.reset_index()
    match_df.columns = ["Team", "Matches"]
    fig = px.bar(match_df, x="Team", y="Matches", text="Matches", color="Team",
                 title="Most Matches Played by Teams (1975-2023)")
    fig.update_traces(textposition="outside")
    _dark(fig, height=650, showlegend=False, plot_bgcolor="#0F172A", paper_bgcolor="#0F172A")
    top_row = match_df.iloc[0]
    return {"fig": fig, "callout": {"label": "Most matches played", "value": top_row["Team"], "delta": f"{int(top_row['Matches'])} matches"}}


def team_most_wins():
    df = get_matches()
    wins = df["Winningteam"].value_counts().head(10).reset_index()
    wins.columns = ["Team", "Wins"]
    fig = px.bar(wins, x="Team", y="Wins", text="Wins", color="Team", color_discrete_map=TEAM_COLORS)
    fig.update_traces(textposition="outside", marker_line_color="white", marker_line_width=2, opacity=0.95)
    _dark(
        fig, height=650, title="Most ODI World Cup Wins (1975-2023)", showlegend=False,
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A", font=dict(size=15),
        xaxis=dict(title="Teams", tickangle=-25, showgrid=False),
        yaxis=dict(title="Matches Won", showgrid=True, gridcolor="rgba(255,255,255,0.1)"),
    )
    top_row = wins.iloc[0]
    return {"fig": fig, "callout": {"label": "Most successful team", "value": top_row["Team"], "delta": f"{top_row['Wins']} wins"}}


def team_knockout():
    df = get_matches()
    knockout_df = df[df["Matchno"].astype(str).str.contains(
        "1st QF|1st SF|Final ODI|2nd QF|3rd QF|4th QF|2nd SF|Final", case=False, na=False)]
    team1, team2 = knockout_df["Team1"].value_counts(), knockout_df["Team2"].value_counts()
    total = team1.add(team2, fill_value=0).sort_values(ascending=False).head(10)
    plot_df = total.reset_index()
    plot_df.columns = ["Team", "Matches"]
    fig = px.bar(plot_df, x="Team", y="Matches", text="Matches", color="Team", color_discrete_map=TEAM_COLORS)
    fig.update_traces(textposition="outside", marker_line_width=2, marker_line_color="white")
    _dark(
        fig, title="Most Knockout Matches Played (1975-2023)", height=650, showlegend=False,
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A", xaxis_title="Teams", yaxis_title="Knockout Matches",
        xaxis=dict(tickangle=-30, showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.08)"), font=dict(size=15, color="white"),
    )
    return {"fig": fig, "callout": None}


def team_performance_heatmap():
    df = get_matches()
    heatmap_data = pd.crosstab(df["Winningteam"], df["Year"])
    heatmap_data["Total"] = heatmap_data.sum(axis=1)
    heatmap_data = heatmap_data.sort_values("Total", ascending=False).drop(columns="Total")
    fig = px.imshow(heatmap_data, text_auto=True, aspect="auto", color_continuous_scale="turbo")
    _dark(
        fig, title="Team Performance Across ICC World Cups", height=750,
        xaxis_title="World Cup Edition", yaxis_title="Teams", font=dict(size=14),
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
        margin=dict(l=140, r=40, t=80, b=60), coloraxis_colorbar=dict(title="Wins"),
    )
    fig.update_xaxes(tickangle=-45)
    return {"fig": fig, "callout": None}


def team_most_consecutive_wins():
    """
    Longest consecutive-win streak per team, processed chronologically.
    A loss or a tie resets a team's streak to zero; an abandoned/
    no-result match is skipped entirely (doesn't break OR extend the
    streak, since nothing was actually decided).
    """
    df = get_matches().copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date")

    current_streak = {}
    best_streak = {}

    for _, row in df.iterrows():
        winner = str(row["Winningteam"]).strip().upper()
        team1, team2 = row["Team1"], row["Team2"]

        if winner in NON_RESULTS:
            continue

        if winner in TIE_RESULTS:
            current_streak[team1] = 0
            current_streak[team2] = 0
            continue

        for team in (team1, team2):
            if winner == team.strip().upper():
                current_streak[team] = current_streak.get(team, 0) + 1
                best_streak[team] = max(best_streak.get(team, 0), current_streak[team])
            else:
                current_streak[team] = 0

    streak_df = pd.DataFrame(
        [{"Team": t, "Consecutive Wins": s} for t, s in best_streak.items()]
    ).sort_values("Consecutive Wins", ascending=False).head(10)

    fig = px.bar(
        streak_df, x="Team", y="Consecutive Wins", text="Consecutive Wins", color="Team",
        color_discrete_map=TEAM_COLORS, title="Most Consecutive Wins in World Cup History",
    )
    fig.update_traces(textposition="outside", marker_line_color="white", marker_line_width=2)
    _dark(
        fig, height=650, showlegend=False, xaxis_title="Team", yaxis_title="Longest Win Streak",
        xaxis=dict(tickangle=-25, showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.08)"),
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
    )
    top_row = streak_df.iloc[0]
    return {
        "fig": fig,
        "callout": {"label": "Longest win streak", "value": top_row["Team"], "delta": f"{int(top_row['Consecutive Wins'])} straight wins"},
    }


# ------------------------------------------------------------------
# VENUE ANALYSIS
# ------------------------------------------------------------------

def venue_most_matches():
    df = get_matches()
    venue_matches = df["Venue"].value_counts().head(15).reset_index()
    venue_matches.columns = ["Venue", "Matches"]
    fig = px.bar(venue_matches, y="Venue", x="Matches", text="Matches", color="Matches",
                 color_continuous_scale="rainbow")
    fig.update_traces(textposition="outside", marker_line_width=1.5, marker_line_color="black")
    _dark(
        fig, title="Top Venues by Matches Hosted", height=650, xaxis_title="Matches Hosted",
        yaxis_title="Venue", font=dict(size=14), plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
        coloraxis_showscale=False,
    )
    return {"fig": fig, "callout": None}


def venue_teams_heatmap():
    df = get_matches()
    team_venue = pd.concat([
        df[["Venue", "Team1"]].rename(columns={"Team1": "Team"}),
        df[["Venue", "Team2"]].rename(columns={"Team2": "Team"}),
    ], ignore_index=True)
    heatmap_data = pd.crosstab(team_venue["Venue"], team_venue["Team"])
    top_venues = heatmap_data.sum(axis=1).sort_values(ascending=False).head(15).index
    top_teams = heatmap_data.sum(axis=0).sort_values(ascending=False).head(10).index
    heatmap_data = heatmap_data.loc[top_venues, top_teams]
    fig = px.imshow(heatmap_data, text_auto=True, color_continuous_scale="YlOrRd", aspect="auto",
                     title="Top 10 Teams vs Top 15 Venues")
    _dark(
        fig, height=900, margin=dict(l=220, r=50, t=80, b=150), coloraxis_colorbar=dict(title="Matches"),
    )
    fig.update_xaxes(title="Teams", tickangle=-45, tickfont=dict(size=12))
    fig.update_yaxes(title="Venues", tickfont=dict(size=11))
    return {"fig": fig, "callout": None}


# def venue_successful_team():
#     df = get_matches()
#     venue_wins = df.groupby(["Venue", "Winningteam"]).size().reset_index(name="Wins")
#     top_team_per_venue = (
#         venue_wins.sort_values(["Venue", "Wins"], ascending=[True, False])
#         .groupby("Venue").first().reset_index()
#     )
#     top_team_per_venue = top_team_per_venue.sort_values("Wins", ascending=False).head(10)
#     fig = px.bar(top_team_per_venue, x="Wins", y="Venue", color="Winningteam", text="Winningteam",
#                  orientation="h", title="Most Successful Team at Each Venue")
#     fig.update_traces(textposition="outside")
#     _dark(fig, height=700, xaxis_title="Wins", yaxis_title="Venue", legend_title="Team")
#     return {"fig": fig, "callout": None}

def venue_successful_team():
    df = get_matches()
    venue_wins = df.groupby(["Venue", "Winningteam"]).size().reset_index(name="Wins")
    top_team_per_venue = (
        venue_wins.sort_values(["Venue", "Wins"], ascending=[True, False])
        .groupby("Venue").first().reset_index()
    )
    top_team_per_venue = top_team_per_venue.sort_values("Wins", ascending=False).head(10)
    
    fig = px.bar(
        top_team_per_venue, 
        x="Wins", 
        y="Venue", 
        color="Winningteam", 
        text="Wins",
        orientation="h", 
        title="Most Successful Team at Each Venue"
    )
    
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,                     
        textfont=dict(size=12, color="#FFFFFF") 
    )
    
    _dark(fig, height=650, xaxis_title="Wins", yaxis_title="Venue", legend_title="Team")
    
    fig.update_layout(
        bargap=0.25,                          
        margin=dict(l=220, r=80, t=60, b=50), 
        yaxis=dict(autorange="reversed")      
    )
    
    return {"fig": fig, "callout": None}


def venue_knockout_hosts():
    df = get_matches()
    knockout_df = df[df["Matchno"].astype(str).str.contains(
        "1st QF|1st SF|Final ODI|2nd QF|3rd QF|4th QF|2nd SF|Final", case=False, na=False)]
    venue_knockouts = knockout_df["Venue"].value_counts().reset_index()
    venue_knockouts.columns = ["Venue", "Knockout Matches"]
    fig = px.bar(venue_knockouts, x="Knockout Matches", y="Venue", orientation="h", text="Knockout Matches",
                 color="Knockout Matches", color_continuous_scale="Reds",
                 title="Top Venues Hosting World Cup Knockout Matches")
    fig.update_traces(textposition="outside", marker_line_width=1.5, marker_line_color="black")
    _dark(
        fig, height=700, xaxis_title="Number of Knockout Matches", yaxis_title="Venue",
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False, font=dict(size=14),
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
    )
    return {"fig": fig, "callout": None}


def venue_win_pattern():
    """
    Bat-first wins vs chase wins per venue, as a grouped bar chart.
    Uses the same 'By' column parsing as innings_wins() (runs = the
    batting-first team defended their total; wickets = the chasing
    team won), broken down per venue instead of tournament-wide.
    Limited to the top 12 venues by matches hosted, so the chart
    stays readable.
    """
    df = get_matches().copy()
    df["By"] = df["By"].astype(str).str.lower()

    def itype(x):
        if "run" in x:
            return "Bat First Wins"
        if "wicket" in x:
            return "Chase Wins"
        return None

    df["WinType"] = df["By"].apply(itype)
    df = df.dropna(subset=["WinType"])

    top_venues = df["Venue"].value_counts().head(12).index
    df = df[df["Venue"].isin(top_venues)]

    pattern = df.groupby(["Venue", "WinType"]).size().reset_index(name="Matches")

    fig = px.bar(
        pattern, x="Venue", y="Matches", color="WinType", barmode="group",
        title="Venue Win Pattern — Bat First vs Chase Wins (Top 12 Venues)",
        color_discrete_map={"Bat First Wins": "#38BDF8", "Chase Wins": "#22C55E"},
    )
    fig.update_traces(marker_line_color="white", marker_line_width=1)
    _dark(
        fig, height=650, xaxis_title="Venue", yaxis_title="Matches", legend_title="",
        xaxis=dict(tickangle=-35), plot_bgcolor="#0F172A", paper_bgcolor="#0F172A",
    )
    return {"fig": fig, "callout": None}


# ------------------------------------------------------------------
# TOSS ANALYSIS
# ------------------------------------------------------------------

def toss_decision():
    df = get_matches()
    toss_decision = df["Tossdecision"].value_counts().reset_index()
    toss_decision.columns = ["Decision", "Count"]
    fig = px.pie(toss_decision, names="Decision", values="Count", color="Decision",
                 color_discrete_map={"bat": "#14CEC5", "field": "#34EE1B"})
    fig.update_traces(textinfo="percent+label", textfont_size=15)
    _dark(fig, height=450, title="Bat First vs Field First", font=dict(size=15),
          legend=dict(orientation="h", y=1.0, x=1.0))
    return {"fig": fig, "callout": None}


def toss_impact():
    df = get_matches().copy()
    df["Result"] = df.apply(
        lambda x: "Toss Winner Won Match" if str(x["Tosswinner"]).strip() == str(x["Winningteam"]).strip()
        else "Toss Winner Lost Match", axis=1,
    )
    impact = df["Result"].value_counts().reset_index()
    impact.columns = ["Result", "Count"]
    fig = px.bar(impact, x="Count", y="Result", orientation="h", text="Count", color="Result",
                 color_discrete_map={"Toss Winner Won Match": "#22C55E", "Toss Winner Lost Match": "#EF4444"})
    fig.update_traces(textposition="outside")
    _dark(fig, height=500, title="Toss Winner vs Match Winner", showlegend=False)
    return {"fig": fig, "callout": None}


def toss_team_decision():
    df = get_matches()
    heatmap_data = pd.crosstab(df["Tosswinner"], df["Tossdecision"])
    fig = px.imshow(heatmap_data, text_auto=True, aspect="auto", color_continuous_scale="reds",
                     title="Toss Decision Preference by Team")
    _dark(fig, height=700, xaxis_title="Toss Decision", yaxis_title="Team", font=dict(size=14))
    fig.update_xaxes(side="top")
    return {"fig": fig, "callout": None}


def toss_impact_by_team():
    df = get_matches()
    toss_wins = df["Tosswinner"].value_counts()
    toss_match_wins = df[df["Tosswinner"] == df["Winningteam"]]["Tosswinner"].value_counts()
    impact = ((toss_match_wins / toss_wins) * 100).fillna(0)
    impact = impact.sort_values(ascending=False).head(10).reset_index()
    impact.columns = ["Team", "Success %"]
    fig = px.bar(impact, x="Success %", y="Team", orientation="h", text="Success %", color="Success %",
                 color_continuous_scale="darkmint", title="Toss Impact by Team (%)")
    fig.update_traces(texttemplate="%{x:.1f}%", textposition="outside")
    _dark(fig, height=600, xaxis_title="Win % After Winning Toss", yaxis_title="Team", coloraxis_showscale=False)
    return {"fig": fig, "callout": None}


def toss_venue_strategy():
    df = get_matches().copy()
    df["Decision_Success"] = df["Tosswinner"] == df["Winningteam"]
    venue_stats = df.groupby(["Venue", "Tossdecision"])["Decision_Success"].mean().reset_index()
    venue_stats["Decision_Success"] *= 100
    top_venues = df["Venue"].value_counts().head(30).index
    venue_stats = venue_stats[venue_stats["Venue"].isin(top_venues)]
    heatmap_data = venue_stats.pivot(index="Venue", columns="Tossdecision", values="Decision_Success").fillna(0)
    fig = px.imshow(heatmap_data, text_auto=".1f", aspect="auto", color_continuous_scale="RdYlGn",
                     title="Bat First vs Field First Success by Venue (%)")
    _dark(fig, height=900, xaxis_title="Toss Decision", yaxis_title="Venue", font=dict(size=15),
          coloraxis_colorbar_title="Win %")
    fig.update_xaxes(side="top")
    return {"fig": fig, "callout": None}


# ------------------------------------------------------------------
# PLAYER ANALYSIS
# ------------------------------------------------------------------

def player_runs_by_edition():
    df = get_batting_stats()
    top = df.sort_values(["Year", "Runs"], ascending=[True, False]).groupby("Year").head(1).reset_index(drop=True)
    top["Year"] = top["Year"].astype(str)
    fig = px.bar(top, x="Year", y="Runs", text="Runs", title="Most Runs in a Single Edition",
                 color="Runs", color_continuous_scale="jet")
    fig.update_traces(textposition="outside", customdata=top[["Player"]],
                       hovertemplate="<b>%{customdata[0]}</b><br>Runs: %{y}<extra></extra>")
    _dark(fig, height=600, showlegend=False, xaxis_title="World Cup Edition", yaxis_title="Runs")
    return {"fig": fig, "callout": None}


def player_wickets_by_edition():
    df = get_bowling_stats()
    top = df.sort_values(["Year", "Wickets"], ascending=[True, False]).groupby("Year").head(1).reset_index(drop=True)
    top["Year"] = top["Year"].astype(str)
    fig = px.bar(top, x="Year", y="Wickets", text="Wickets", title="Most Wickets in a Single Edition",
                 color="Wickets", color_continuous_scale="rainbow")
    fig.update_traces(textposition="outside", customdata=top[["Player"]],
                       hovertemplate="<b>%{customdata[0]}</b><br>Wickets: %{y}<extra></extra>")
    _dark(fig, height=600, showlegend=False, xaxis_title="World Cup Edition", yaxis_title="Wickets")
    return {"fig": fig, "callout": None}


def player_most_runs_wc():
    return _leaderboard(get_alltime_runs(), "Runs", "Top 10 Run Scorers in ICC World Cup History", "Turbo")


def player_most_wickets_wc():
    return _leaderboard(get_alltime_wickets(), "Wickets", "Top 10 Wicket Takers in ICC World Cup History", "Turbo")


def player_most_100s():
    return _leaderboard(get_alltime_runs(), "100s", "Top 10 Century Scorers in ICC World Cup History", "Turbo")


def player_most_50s():
    return _leaderboard(get_alltime_runs(), "50s", "Top 10 Fifty Scorers in ICC World Cup History", "Turbo")


def player_best_average():
    return _leaderboard(get_alltime_runs(), "Average", "Top 10 Batting Averages in ICC World Cup History", "rainbow")


def player_best_strike_rate():
    return _leaderboard(get_alltime_runs(), "Strike Rate", "Top 10 Best Strike Rates in ICC World Cup History", "rainbow")


def player_most_5w():
    return _leaderboard(get_alltime_wickets(), "5W", "Top 10 Five-Wicket Hauls in ICC World Cup History", "Turbo")


def player_most_matches():
    return _leaderboard(get_alltime_matches(), "Matches", "Most Matches Played in ICC World Cup History", "Turbo")


def player_best_bowling_figures():
    """
    BBI ("7/57" style strings) can't be used directly as a bar chart's
    numeric axis — Plotly treats a text column as categorical, not a
    magnitude, which is why this chart previously showed oddly thin,
    inconsistent bars with no real length-to-value relationship.

    Fixed by parsing the actual wickets-taken number out of BBI and
    using THAT as the bar length (the real "how good is this figure"
    signal), sorted by wickets first and runs-conceded second as the
    conventional tiebreaker — same sort a real cricket scorecard would
    use. The full "7/57" text still displays on each bar.
    """
    df = get_alltime_wickets().copy()
    parsed = df["BBI"].astype(str).str.extract(r"(\d+)/(\d+)")
    df["BBI_Wickets"] = parsed[0].astype(float)
    df["BBI_Runs"] = parsed[1].astype(float)
    df = df.dropna(subset=["BBI_Wickets"])

    top_df = df.sort_values(by=["BBI_Wickets", "BBI_Runs"], ascending=[False, True]).head(10)

    fig = px.bar(
        top_df, x="BBI_Wickets", y="Player", orientation="h", text="BBI",
        color="BBI_Wickets", color_continuous_scale="Turbo",
        title="Best Bowling Figures in ICC World Cup History",
    )
    fig.update_traces(
        textposition="outside", marker_line_color="white", marker_line_width=1.5,
        customdata=top_df[["Team", "Matches", "BBI"]],
        hovertemplate="<b>%{customdata[2]}</b><br>Team: %{customdata[0]}<br>Matches: %{customdata[1]}<extra></extra>",
    )
    _dark(
        fig, height=700, xaxis_title="Wickets Taken", yaxis_title="Player",
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False,
        plot_bgcolor="#0F172A", paper_bgcolor="#0F172A", font=dict(size=14),
    )
    top_row = top_df.iloc[0]
    return {
        "fig": fig,
        "callout": {"label": "Best figures", "value": top_row["Player"], "delta": f"{top_row['BBI']}"},
    }


def player_best_economy():
    # NOTE: kept as `ascending=False` (worst-to-best) to match the
    # original Streamlit app's behaviour exactly, even though a lower
    # economy is technically better bowling.
    return _leaderboard(get_alltime_wickets(), "Economy", "Bowling Economy in ICC World Cup History", "Turbo")


# ------------------------------------------------------------------
# CATEGORY REGISTRY — drives the Graphs menu + URLs
# ------------------------------------------------------------------

# Maps each category to a CSS accent class (used by menu-btn / hero styling)
CATEGORY_COLORS = {
    "match": "",          # default lime
    "team": "c-gold",
    "venue": "c-teal",
    "toss": "c-ball",
    "player": "c-violet",
}

CATEGORIES = {
    "match": {
        "title": "Match Analysis",
        "icon": "activity",
        "charts": {
            "edition": {"title": "Matches Per Edition", "func": match_per_edition},
            "results": {"title": "Match Results", "func": match_results},
            "innings": {"title": "1st vs 2nd Innings Wins", "func": innings_wins},
            "margin": {"title": "Average Winning Margin by Edition", "func": margin_analysis},
            "biggest-runs": {"title": "Biggest Wins by Runs (Top 10)", "func": biggest_wins_runs},
            "biggest-wickets": {"title": "Biggest Wins by Wickets (Top 10)", "func": biggest_wins_wickets},
        },
    },
    "team": {
        "title": "Team Analysis",
        "icon": "shield",
        "charts": {
            "most-matches": {"title": "Most Matches Played (1975-2023)", "func": team_most_matches},
            "most-wins": {"title": "Most Wins (1975-2023)", "func": team_most_wins},
            "knockout": {"title": "Knockout Matches Played", "func": team_knockout},
            "performance": {"title": "Team Performance Heatmap", "func": team_performance_heatmap},
            "consecutive-wins": {"title": "Most Consecutive Wins", "func": team_most_consecutive_wins},
        },
    },
    "venue": {
        "title": "Venue Analysis",
        "icon": "map_pin",
        "charts": {
            "matches": {"title": "Most Matches Played at a Venue", "func": venue_most_matches},
            "teams": {"title": "Teams vs Venues", "func": venue_teams_heatmap},
            "successful-team": {"title": "Most Successful Team per Venue", "func": venue_successful_team},
            "knockout": {"title": "Knockout Matches Hosted", "func": venue_knockout_hosts},
            "win-pattern": {"title": "Venue Win Pattern (Bat First vs Chase)", "func": venue_win_pattern},
        },
    },
    "toss": {
        "title": "Toss Analysis",
        "icon": "dices",
        "charts": {
            "decision": {"title": "Bat First vs Field First", "func": toss_decision},
            "impact": {"title": "Toss Winner vs Match Winner", "func": toss_impact},
            "team-decision": {"title": "Toss Decisions by Team", "func": toss_team_decision},
            "impact-team": {"title": "Toss Win % by Team", "func": toss_impact_by_team},
            "venue-strategy": {"title": "Venue Strategy Heatmap", "func": toss_venue_strategy},
        },
    },
    "player": {
        "title": "Player Analysis",
        "icon": "users",
        "charts": {
            "runs-edition": {"title": "Most Runs in a Single Edition", "func": player_runs_by_edition},
            "wickets-edition": {"title": "Most Wickets in a Single Edition", "func": player_wickets_by_edition},
            "runs-wc": {"title": "Most Runs in WC History", "func": player_most_runs_wc},
            "wickets-wc": {"title": "Most Wickets in WC History", "func": player_most_wickets_wc},
            "hundreds": {"title": "Most Hundreds in WC History", "func": player_most_100s},
            "fifties": {"title": "Most Fifties in WC History", "func": player_most_50s},
            "strike-rate": {"title": "Best Strike Rates in WC History", "func": player_best_strike_rate},
            "average": {"title": "Best Averages in WC History", "func": player_best_average},
            "five-wicket": {"title": "Most 5W Hauls in WC History", "func": player_most_5w},
            "most-matches": {"title": "Most Matches Played in WC History", "func": player_most_matches},
            "bowling-figures": {"title": "Best Bowling Figures in WC History", "func": player_best_bowling_figures},
            "economy": {"title": "Bowling Economy in WC History", "func": player_best_economy},
        },
    },
}
