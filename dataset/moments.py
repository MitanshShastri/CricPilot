"""
World Cup Moments — a curated gallery of famous ICC Cricket World Cup
moments. Unlike the rest of this app, these aren't derived purely from
the CSVs (a "moment" is a story, not just a stat), but every entry
here is checked against the real match data where applicable, and the
facts are historically accurate.

Photos are optional: drop a file at
    static/moments/<slug>.jpg
and it will be used automatically. Until then, a styled placeholder
is shown instead so the feature works fully without photos.
"""

MOMENTS = [
    {
        "slug": "1983-final",
        "title": "The Upset That Changed Cricket",
        "year": "1983",
        "teams": "India vs West Indies",
        "summary": "India shock two-time champions West Indies to win their first title.",
        "caption": (
            "Written off by almost everyone, Kapil Dev's India bowled out the "
            "two-time defending champions West Indies for 140 at Lord's, "
            "winning by 43 runs. It remains one of the biggest upsets in "
            "cricket history — and the moment that changed how India related "
            "to the sport forever."
        ),
    },
    {
        "slug": "1975-first-final",
        "title": "Where It All Began",
        "year": "1975",
        "teams": "Australia vs West Indies",
        "summary": "West Indies win the inaugural Cricket World Cup at Lord's.",
        "caption": (
            "The very first Cricket World Cup final. Clive Lloyd's 102 "
            "powered West Indies to 291, and they held on to beat Australia "
            "by 17 runs at Lord's — the beginning of a run that would make "
            "them the tournament's first dynasty, with back-to-back titles "
            "in 1975 and 1979."
        ),
    },
    {
        "slug": "2019-boundary-count",
        "title": "Settled by a Boundary Count",
        "year": "2019",
        "teams": "England vs New Zealand",
        "summary": "The final ends in a Super Over tie — England win on boundary count.",
        "caption": (
            "The most dramatic final in the tournament's history. The match "
            "finished tied, the Super Over finished tied too — and England "
            "were declared champions on the boundary-count rule, having hit "
            "more fours and sixes across the match. New Zealand's heartbreak "
            "remains one of the cruellest finishes in sport."
        ),
    },
    {
        "slug": "2023-record-win",
        "title": "A 309-Run Demolition",
        "year": "2023",
        "teams": "Australia vs Netherlands",
        "summary": "Australia's biggest win by runs in World Cup history.",
        "caption": (
            "Australia posted 399/8 and bowled Netherlands out for 90, "
            "winning by 309 runs — the largest margin of victory by runs in "
            "Cricket World Cup history. A reminder of the gulf that can "
            "still open up between the top sides and the associate nations."
        ),
    },
    {
        "slug": "1975-india-east-africa",
        "title": "A Ten-Wicket Statement",
        "year": "1975",
        "teams": "East Africa vs India",
        "summary": "India's biggest win by wickets in World Cup history — a 10-wicket rout.",
        "caption": (
            "In the very first World Cup, India chased down East Africa's "
            "total without losing a single wicket — a 10-wicket win, still "
            "India's largest wicket-margin victory in World Cup history "
            "nearly five decades later."
        ),
    },
    {
        "slug": "australia-streak",
        "title": "27 Straight Wins",
        "year": "1999\u20132011",
        "teams": "Australia",
        "summary": "Australia's unbeaten World Cup run spanning three tournaments.",
        "caption": (
            "Between 1999 and 2011, Australia won 27 consecutive World Cup "
            "matches — an unbeaten streak spanning three entire tournaments "
            "(1999, 2003, 2007) plus the start of 2011, and three straight "
            "titles along the way. It's the longest win streak in World Cup "
            "history by a wide margin."
        ),
    },
    {
        "slug": "2023-final",
        "title": "Australia's Sixth Star",
        "year": "2023",
        "teams": "India vs Australia",
        "summary": "Australia beat host nation India in Ahmedabad to win a record 6th title.",
        "caption": (
            "In front of a record home crowd at the Narendra Modi Stadium, "
            "Travis Head's century silenced the stadium as Australia chased "
            "down India's total, winning by 6 wickets to claim an "
            "unprecedented sixth World Cup title."
        ),
    },
    {
        "slug": "1987-final",
        "title": "Decided by a Single Over",
        "year": "1987",
        "teams": "Australia vs England",
        "summary": "Australia win their first title by the tournament's narrowest margin.",
        "caption": (
            "At Eden Gardens, Australia beat England by just 7 runs to win "
            "their first ever World Cup title — one of the closest finals "
            "in the tournament's history, and the start of what would "
            "become the most successful era in World Cup history for "
            "any team."
        ),
    },
]


def get_moment(slug):
    for m in MOMENTS:
        if m["slug"] == slug:
            return m
    return None
