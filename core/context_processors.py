# Bumping this forces every browser to fetch fresh CSS/JS instead of a
# cached copy — increment it any time you edit static/css/style.css or
# static/js/theme.js and want to guarantee the change shows up.
ASSET_VERSION = "25"


def asset_version(request):
    return {"ASSET_VERSION": ASSET_VERSION}
