# CricPilot

A full-stack Django cricket analytics platform covering every ICC Men's
Cricket World Cup from 1975–2023, plus a live, ML-powered prediction
system for the 2027 tournament. Originally ported from a Streamlit
prototype, then rebuilt from the ground up.

## What this actually is

Not a static stats dashboard — the prediction system uses **real trained
machine learning models** (not a lookup table or a hand-picked formula),
and the underlying data (ICC rankings, qualification standings) is
**live**: edit a CSV file, and every dependent page — rankings, qualifiers,
pool seeding, match predictions, the predicted champion — updates on the
very next page load. No caching, no rebuild step, no restart.

## 📸 Screenshots

### 🏠 Home Page

![Home](screenshots/home.png)

---

### 📊 Analytics Dashboard

![Data](screenshots/data.png)

---

### 🤖 AI Prediction

![Prediction](screenshots/prediction.png)

---

### 📈 ICC Rankings

![Rankings](screenshots/ranking.png)

---

### 🏆 World Cup Moments

![Moments](screenshots/moments.png)

---

### 👤 Player Analysis(Visualization)

![Player analysis(Visualization)](screenshots/stats_1.png)

### 👤 Player Analysis(Dataset)

![Player analysis(Dataset)](screenshots/stats.png)



## Features

### Archives & Data
- **Match-by-Match Records** — browse all 502 historical matches by
  team, venue, or edition, with search
- **Champions Gallery** — every World Cup winner, computed live from
  the actual final-match data (not hardcoded)
- **World Cup Moments** — an 88-entry, fully photo-backed gallery of
  historic moments (1975–2023), each with a fact-checked caption.
  Entirely CSV-driven (`data/moments.csv`) — add a new moment by adding
  a row and dropping a photo in `static/moments/`, no code changes
- **Data Center / CSV Analyzer** — upload your own cricket CSV and get
  an instant EDA summary (column info, missing values, stats). Validates
  the file actually looks cricket-related before accepting it
- **ICC Rankings** — live-read from `data/icc_rankings.csv` on every
  request, no caching

### Player Stats & Graphs
- Edition-by-edition batting/bowling leaderboards, all-time records
- **33 interactive Plotly charts** across 5 categories (Match, Team,
  Venue, Toss, Player analysis)

### 2027 Prediction System
- **ELO rating engine** (`core/elo.py`) — built from all 502 historical
  matches, chronologically processed, same principle as a chess rating
- **Real trained ML models** (`predictions/ml_models.py`) — Decision
  Tree, KNN, and Random Forest classifiers (ensemble-averaged for win
  probability), plus Linear and Polynomial Regression for an estimated
  winning margin. Trained fresh on every request from live match data,
  validated with a chronological train/test split (not a random one —
  you can't train on a match that hasn't been "played" yet)
- **Full bracket predictor**, matching the ICC's actual revised 2027
  format: Super Series (bottom 3 teams) → two Round-2 groups of 6 →
  Super 7 round robin → Semifinals → Final. Every stage lets you pick
  any two teams from that stage and see a real model-driven prediction,
  including the individual breakdown from each of the 3 classifiers
- **Qualification model** — 2 hosts (South Africa, Zimbabwe) + top 8 by
  current ICC ranking + top 4 by ICC World Cup League 2 standings

### Design
- 15 themes (1 light, 14 dark/aesthetic variants), swappable via the
  navbar, persisted in `localStorage`
- Self-hosted fonts, icons (inline Lucide SVGs via a custom `{% icon %}`
  tag), and flags (`{% flag %}` tag) — zero external CDN dependencies,
  so nothing breaks behind a firewall, ad-blocker, or offline

## Tech stack

- **Backend**: Django 5.1
- **Data**: Pandas (CSV-based, no database beyond Django's own
  session/auth tables)
- **ML**: scikit-learn (Decision Tree, KNN, Random Forest, Linear &
  Polynomial Regression)
- **Charts**: Plotly
- **Frontend**: Django templates, vanilla CSS (no framework) + vanilla JS
  for the theme picker

## Project structure

```
worldcup_django/
├── config/            # Django project settings, root URL routing
├── core/               # Home page, shared data-loading layer (core/data.py),
│                        # ELO engine (core/elo.py), icon/flag template tags
├── dataset/            # Archives, Data Center, Moments gallery, CSV Analyzer
├── playerstats/        # Batting/bowling leaderboards
├── graphs/              # All 33 Plotly charts
├── predictions/        # ELO ratings, qualifiers, ML models, bracket predictor
├── data/                # All CSV data sources (see below)
├── static/
│   ├── css/style.css   # The entire design system, including all 15 themes
│   │                     # as CSS variable overrides
│   ├── fonts/, flags/, moments/, images/, js/
└── templates/
    ├── base.html        # Navbar + theme picker, shared by every page
    └── partials/table.html  # Reusable table renderer
```

## Data sources (`data/`)

| File | What it is | Update frequency |
|---|---|---|
| `wc_matches.csv` | Every World Cup match, 1975–2023 (502 rows) | Never (fixed history) |
| `batting_stats.csv`, `bowling_stats.csv` | Edition-wise player stats | Never |
| `all_time_batting.csv`, `all_time_bowling.csv`, `keepers.csv`, `fielders.csv`, `matches.csv` | All-time player records | Never |
| `moments.csv` | The Moments gallery (88 entries) | Whenever you add a new moment |
| `icc_rankings.csv` | Current ICC Men's ODI rankings | **Manually, periodically** — this is what drives "live" predictions |
| `league2_points.csv` | ICC World Cup League 2 standings | Manually, as real standings change |

**Important:** none of this auto-syncs with the real ICC website — there's
no public API for it. "Live" means the app never caches a stale copy of
whatever's in these files; *you* are the one who updates the source data
when you want fresher numbers. Since match history is permanently fixed,
only `icc_rankings.csv` and `league2_points.csv` realistically need
periodic updates.

## Setup

Requires **Python 3.10–3.13**.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open http://127.0.0.1:8000/

## Deploying (Render)

The project is production-ready via `gunicorn` + `whitenoise` (no separate
database or static file host needed — everything static is served
in-process, and all app data lives in the CSVs).

1. Push this repo to GitHub
2. On Render: New → Web Service → connect the repo
3. **Build command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
4. **Start command:** `gunicorn config.wsgi:application`
5. Environment variables: `DEBUG=False`, `SECRET_KEY=<generate a real one>`
6. Deploy

Updating `icc_rankings.csv` afterward means editing it locally, committing,
and pushing — Render redeploys automatically and picks up the change (its
free-tier filesystem doesn't persist manual edits across restarts).

## Honest limitations

- **Prediction confidence isn't backtested against real-world outcomes**
  beyond the classifier accuracy shown during training (69.6% / 66.3% /
  68.5% on held-out 2019/2023 matches) — it's a genuine trained model,
  but nobody's verified its predictions against an actual 2027 result
  yet, because that hasn't happened.
- **No automated rankings scraper.** Building one was considered and
  deliberately not built — cricket ranking sites don't offer a public
  API, scraping is fragile (breaks silently if the site's HTML changes),
  and for a project at this scale, manually updating one CSV file
  periodically is a perfectly reasonable tradeoff.
- **No automated test suite.** Every feature here has been manually
  verified (HTTP status checks, real screenshot comparisons, live
  data-update proofs) during development, but there's no `pytest` suite
  a CI pipeline could run automatically.

## 👨‍💻 Author

**Mitansh Shastri**

- GitHub: https://github.com/MitanshShastri
- LinkedIn: https://www.linkedin.com/in/mitansh-shastri-3993603a8/?lipi=urn%3Ali%3Apage%3Ad_flagship3_feed%3Bb2uyigRWQhSs%2BaKaHEucLA%3D%3D

---

## 📄 License

This project is licensed under the **MIT License**.

Copyright (c) 2026 Mitansh Shastri

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, subject to the conditions of the MIT License.

See the LICENSE file for complete details.