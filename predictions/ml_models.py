"""
Real, trained ML models for match prediction — built on top of the ELO
rating history already computed in core/elo.py.

Two separate tasks, matching what was actually asked for:

1. CLASSIFICATION — predict the winner of a match (Team1 win / lose)
   using pre-match ELO ratings as features. Compares Decision Tree,
   KNN, and Random Forest classifiers, each with a confusion matrix.

2. REGRESSION — predict the winning margin (in runs) from the ELO
   rating gap between the two teams. Compares plain Linear Regression
   against Polynomial Regression (degree 2).

Both use a CHRONOLOGICAL train/test split (train on older matches,
test on the most recent editions) rather than a random split — a
random split would leak future information into training, which
isn't how you'd ever actually get to use this model in real life
(you can't train on a match that hasn't been played yet).
"""
import re

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.metrics import accuracy_score, confusion_matrix, r2_score, mean_absolute_error

from core.data import get_matches, get_icc_rankings
from core.elo import compute_elo_ratings, get_team_rating

TEST_EDITIONS = {"WC 2019", "WC 2023"}  # held out for testing, never trained on


# ------------------------------------------------------------------
# CLASSIFICATION: predict the match winner
# ------------------------------------------------------------------

def build_classification_dataset():
    """
    One row per decisive match, with pre-match ELO ratings as features.
    Target: 1 if Team1 won, 0 if Team2 won. Ties and abandoned matches
    are dropped — this is a binary win/loss classifier, not a 3-class one.
    """
    _, history = compute_elo_ratings()
    df = pd.DataFrame(history)
    df = df[df["Winner"] != "MATCH TIED"].copy()

    df["Team1Wins"] = (df["Winner"].str.strip().str.upper() == df["Team1"].str.strip().str.upper()).astype(int)
    df["EloDiff"] = df["Rating1_Before"] - df["Rating2_Before"]

    features = df[["Rating1_Before", "Rating2_Before", "EloDiff"]]
    target = df["Team1Wins"]
    is_test = df["Year"].isin(TEST_EDITIONS)

    return features, target, is_test


def train_classifiers():
    """
    Trains Decision Tree, KNN, and Random Forest on the same
    chronological split and returns accuracy + confusion matrix for each.
    """
    X, y, is_test = build_classification_dataset()
    X_train, X_test = X[~is_test], X[is_test]
    y_train, y_test = y[~is_test], y[is_test]

    # KNN needs scaled features (it's distance-based); trees don't care.
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models = {
        "Decision Tree": DecisionTreeClassifier(max_depth=4, random_state=42),
        "KNN (k=7)": KNeighborsClassifier(n_neighbors=7),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42),
    }

    results = {}
    for name, model in models.items():
        if name.startswith("KNN"):
            model.fit(X_train_scaled, y_train)
            preds = model.predict(X_test_scaled)
        else:
            model.fit(X_train, y_train)
            preds = model.predict(X_test)

        acc = accuracy_score(y_test, preds)
        cm = confusion_matrix(y_test, preds, labels=[1, 0])  # [ [TP,FN], [FP,TN] ] w.r.t. "Team1 wins"

        results[name] = {
            "accuracy": round(acc * 100, 1),
            "confusion_matrix": cm.tolist(),
            "n_test": len(y_test),
        }

    return results, len(X_train), len(X_test)


# ------------------------------------------------------------------
# REGRESSION: predict the winning margin (runs)
# ------------------------------------------------------------------

def build_regression_dataset():
    """
    One row per run-margin-decided match (excludes wicket-margin wins,
    ties, no-results — those aren't measured in the same unit). Feature
    is the ELO gap between winner and loser; target is the margin.
    """
    matches = get_matches().copy()
    matches["By"] = matches["By"].astype(str)
    matches["Date"] = pd.to_datetime(matches["Date"])

    _, history = compute_elo_ratings()
    hist_df = pd.DataFrame(history)

    # Match each run-decided game to its pre-match ratings via Date+Team1+Team2
    run_matches = matches[matches["By"].str.contains("run", case=False, na=False)].copy()
    run_matches["Margin"] = run_matches["By"].str.extract(r"(\d+)").astype(float)

    merged = run_matches.merge(
        hist_df[["Date", "Team1", "Team2", "Rating1_Before", "Rating2_Before"]],
        on=["Date", "Team1", "Team2"], how="inner",
    )
    merged["EloDiff"] = merged["Rating1_Before"] - merged["Rating2_Before"]
    merged = merged.dropna(subset=["Margin", "EloDiff"])

    is_test = merged["Year"].isin(TEST_EDITIONS)
    X = merged[["EloDiff"]]
    y = merged["Margin"]
    return X, y, is_test


def train_regressions():
    """
    Fits plain Linear Regression and a degree-2 Polynomial Regression
    on the same chronological split, comparing R² and mean absolute
    error on the held-out test editions.
    """
    X, y, is_test = build_regression_dataset()
    X_train, X_test = X[~is_test], X[is_test]
    y_train, y_test = y[~is_test], y[is_test]

    results = {}

    # --- Linear ---
    lin = LinearRegression()
    lin.fit(X_train, y_train)
    lin_preds = lin.predict(X_test)
    results["Linear Regression"] = {
        "r2": round(r2_score(y_test, lin_preds), 3),
        "mae": round(mean_absolute_error(y_test, lin_preds), 1),
    }

    # --- Polynomial (degree 2) ---
    poly = PolynomialFeatures(degree=2)
    X_train_poly = poly.fit_transform(X_train)
    X_test_poly = poly.transform(X_test)
    poly_model = LinearRegression()
    poly_model.fit(X_train_poly, y_train)
    poly_preds = poly_model.predict(X_test_poly)
    results["Polynomial Regression (deg 2)"] = {
        "r2": round(r2_score(y_test, poly_preds), 3),
        "mae": round(mean_absolute_error(y_test, poly_preds), 1),
    }

    # Data for the fit-curve chart: sorted training points + both curves
    x_range = pd.DataFrame({"EloDiff": np.linspace(X["EloDiff"].min(), X["EloDiff"].max(), 100)})
    lin_curve = lin.predict(x_range)
    poly_curve = poly_model.predict(poly.transform(x_range))

    return {
        "results": results,
        "x_range": x_range["EloDiff"].tolist(),
        "lin_curve": lin_curve.tolist(),
        "poly_curve": poly_curve.tolist(),
        "train_x": X_train["EloDiff"].tolist(),
        "train_y": y_train.tolist(),
        "test_x": X_test["EloDiff"].tolist(),
        "test_y": y_test.tolist(),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }


# ------------------------------------------------------------------
# PRODUCTION MODELS — trained on ALL historical data, used to predict
# real, unplayed 2027 matchups (as opposed to train_classifiers() /
# train_regressions() above, which hold out 2019/2023 specifically to
# report honest accuracy on unseen data). For an actual future match
# there's no reason to withhold any historical data from training —
# the whole point here is to use everything we know.
# ------------------------------------------------------------------

def train_production_models():
    """
    Trains Decision Tree, KNN, and Random Forest classifiers (win/loss)
    plus Linear and Polynomial regressions (margin) on the full match
    history. Called once per request and the fitted models are reused
    across every matchup prediction needed on that page, rather than
    retraining from scratch for every single team pairing.
    """
    X_clf, y_clf, _ = build_classification_dataset()
    scaler = StandardScaler().fit(X_clf)
    X_clf_scaled = scaler.transform(X_clf)

    dt = DecisionTreeClassifier(max_depth=4, random_state=42).fit(X_clf, y_clf)
    knn = KNeighborsClassifier(n_neighbors=7).fit(X_clf_scaled, y_clf)
    rf = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42).fit(X_clf, y_clf)

    X_reg, y_reg, _ = build_regression_dataset()
    lin = LinearRegression().fit(X_reg, y_reg)
    poly = PolynomialFeatures(degree=2)
    X_reg_poly = poly.fit_transform(X_reg)
    poly_model = LinearRegression().fit(X_reg_poly, y_reg)

    return {
        "decision_tree": dt, "knn": knn, "random_forest": rf, "scaler": scaler,
        "linear": lin, "poly_transform": poly, "poly_model": poly_model,
    }


def get_current_team_features(team, elo_ratings, icc_lookup):
    """A team's current ELO rating (from full match history) — the
    same feature basis the classifiers were trained on."""
    return get_team_rating(team, elo_ratings)


def predict_matchup_ml(team1, team2, models, elo_ratings):
    """
    Predicts a real head-to-head matchup using the trained production
    models — an ensemble of Decision Tree, KNN, and Random Forest for
    win probability, plus the regression models for an estimated
    winning margin. This is what actually drives the 2027 bracket now,
    not a hand-picked formula.
    """
    r1 = get_team_rating(team1, elo_ratings)
    r2 = get_team_rating(team2, elo_ratings)
    diff = r1 - r2

    X_pred = pd.DataFrame([{"Rating1_Before": r1, "Rating2_Before": r2, "EloDiff": diff}])
    X_pred_scaled = models["scaler"].transform(X_pred)

    probs = {
        "Decision Tree": models["decision_tree"].predict_proba(X_pred)[0][1],
        "KNN": models["knn"].predict_proba(X_pred_scaled)[0][1],
        "Random Forest": models["random_forest"].predict_proba(X_pred)[0][1],
    }
    ensemble_prob = sum(probs.values()) / len(probs)

    winner = team1 if ensemble_prob >= 0.5 else team2
    confidence = ensemble_prob if ensemble_prob >= 0.5 else 1 - ensemble_prob

    # Regression-estimated margin, for context (only meaningful in the
    # direction the models already predict as the winner).
    X_margin = pd.DataFrame([{"EloDiff": abs(diff)}])
    lin_margin = models["linear"].predict(X_margin)[0]
    poly_margin = models["poly_model"].predict(models["poly_transform"].transform(X_margin))[0]

    return {
        "team1": team1,
        "team2": team2,
        "winner": winner,
        "confidence": round(confidence * 100, 1),
        "team1_prob": round(ensemble_prob * 100, 1),
        "team2_prob": round((1 - ensemble_prob) * 100, 1),
        "model_breakdown": {name: round(p * 100, 1) for name, p in probs.items()},
        "estimated_margin_linear": round(max(lin_margin, 0), 1),
        "estimated_margin_poly": round(max(poly_margin, 0), 1),
    }
