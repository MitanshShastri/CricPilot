from django.shortcuts import render
from django.http import Http404
from .charts import CATEGORIES, CATEGORY_COLORS


def index(request):
    """Main graph menu: Match / Team / Venue / Toss / Player analysis."""
    total_charts = sum(len(cat["charts"]) for cat in CATEGORIES.values())
    items = [
        (slug, cat["title"], cat["icon"], CATEGORY_COLORS.get(slug, ""), len(cat["charts"]))
        for slug, cat in CATEGORIES.items()
    ]
    context = {
        "active": "graphs",
        "items": items,
        "total_charts": total_charts,
        "total_categories": len(CATEGORIES),
    }
    return render(request, "graphs/index.html", context)


def category_menu(request, category):
    """Submenu listing every chart inside one category."""
    if category not in CATEGORIES:
        raise Http404("Unknown category")

    cat = CATEGORIES[category]
    charts = [(slug, c["title"]) for slug, c in cat["charts"].items()]
    context = {
        "active": "graphs",
        "category": category,
        "category_title": cat["title"],
        "category_icon": cat["icon"],
        "color_class": CATEGORY_COLORS.get(category, ""),
        "charts": charts,
    }
    return render(request, "graphs/category.html", context)


def chart_detail(request, category, chart):
    """Renders a single Plotly chart (+ optional highlight callout)."""
    if category not in CATEGORIES or chart not in CATEGORIES[category]["charts"]:
        raise Http404("Unknown chart")

    cat = CATEGORIES[category]
    chart_info = cat["charts"][chart]
    result = chart_info["func"]()

    fig_html = result["fig"].to_html(full_html=False, include_plotlyjs=False, config={"responsive": True})

    context = {
        "active": "graphs",
        "category": category,
        "category_title": cat["title"],
        "category_icon": cat["icon"],
        "chart_title": chart_info["title"],
        "fig_html": fig_html,
        "callout": result.get("callout"),
    }
    return render(request, "graphs/chart_detail.html", context)
