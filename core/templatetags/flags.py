"""
Renders a real SVG country flag (self-hosted, from static/flags/) next
to a team name — no emoji, no CDN.

England and Scotland deliberately use their own cricket flags
(St George's Cross / Saltire) rather than the UK Union Jack, since
that's what's actually shown on cricket broadcasts.

West Indies and East Africa are multi-nation composite cricket teams
with no single national flag, so they render without one rather than
guessing at a wrong country.
"""
from django import template
from django.utils.safestring import mark_safe
from django.templatetags.static import static

register = template.Library()

TEAM_FLAG_CODES = {
    "AFGHANISTAN": "af",
    "AUSTRALIA": "au",
    "BANGLADESH": "bd",
    "BDA": "bm",              # Bermuda
    "CANADA": "ca",
    "EAST AFRICA": "ea",         # East African Community flag — the region's
                                  # most recognized flag; the 1975 "East
                                  # Africa" cricket team predates and has no
                                  # flag of its own, so this stands in for it
    "ENGLAND": "gb-eng",
    "INDIA": "in",
    "IRELAND": "ie",
    "KENYA": "ke",
    "NAMIBIA": "na",
    "NEPAL": "np",
    "NETHERLANDS": "nl",
    "NEW ZEALAND": "nz",
    "OMAN": "om",
    "PAKISTAN": "pk",
    "SCOTLAND": "gb-sct",
    "SOUTH AFRICA": "za",
    "SRI LANKA": "lk",
    "UNITED ARAB EMIRATES": "ae",
    "UNITED STATES": "us",
    "WEST INDIES": "wi",         # Team flag (maroon), not a national flag — WI is a multi-nation team
    "ZIMBABWE": "zw",
}


@register.simple_tag
def flag(team_name, size=18):
    if not team_name:
        return ""
    code = TEAM_FLAG_CODES.get(str(team_name).strip().upper())
    width = int(size * 4 / 3)

    if not code:
        # Neutral placeholder for teams with no reliable flag (e.g. East
        # Africa, a defunct composite team) — a plain dot, not a guess
        # at a fake flag.
        return mark_safe(
            f'<span class="flag-icon flag-placeholder" style="width:{width}px;height:{size}px;" '
            f'title="No flag available"></span>'
        )

    url = static(f"flags/{code}.svg")
    return mark_safe(
        f'<img src="{url}" width="{width}" height="{size}" class="flag-icon" '
        f'alt="" loading="lazy">'
    )
