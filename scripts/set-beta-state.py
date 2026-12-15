#!/usr/bin/env python3
"""Switch the Android beta enrollment state for beta.html, android.html, index.html and support.html.

  python3 scripts/set-beta-state.py closed
  python3 scripts/set-beta-state.py open --confirm-open

Elements marked data-state="open"|"closed" are shown/hidden with the `hidden`
attribute, so the closed state exposes no actionable enrollment links.
Opening is refused unless --confirm-open is given and the enrollment URLs are
exactly the approved ones. This script never touches Google Group or Play settings.
"""
import re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FILES = ("beta.html", "android.html", "index.html", "support.html")
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSeOms9RxIt9rcM4zTHnVh5uGf1qxz3UK9eunAtO_0C7RnkKkQ/viewform"
GROUP_URL = "https://groups.google.com/g/85blends-android-beta"
PLAY_URL = "https://play.google.com/apps/testing/com.eightyfiveblends.android"
TAG = re.compile(r'<[a-zA-Z][^<>]*\bdata-state="(open|closed)"[^<>]*>')

def apply_state(html, state):
    assert state in ("open", "closed")
    def fix(m):
        tag = re.sub(r'\s+hidden(?=[\s>])', '', m.group(0))
        if m.group(1) != state:
            tag = tag[:-1] + ' hidden>'
        return tag
    html = TAG.sub(fix, html)
    return re.sub(r'<body data-beta="(open|closed)"', f'<body data-beta="{state}"', html, count=1)

def current_state(html):
    return re.search(r'<body data-beta="(open|closed)"', html).group(1)

def check_state(html, state):
    """Return a list of problems (empty = consistent)."""
    problems = []
    if current_state(html) != state:
        problems.append(f"body data-beta is not {state}")
    for m in TAG.finditer(html):
        hidden = bool(re.search(r'\shidden[\s>]', m.group(0)))
        if hidden != (m.group(1) != state):
            problems.append(f"{m.group(0)[:60]} wrongly {'hidden' if hidden else 'visible'} in {state} state")
    return problems

def check_open_urls(html):
    problems = []
    for url in (FORM_URL, GROUP_URL, PLAY_URL):
        if f'href="{url}"' not in html:
            problems.append(f"missing enrollment URL {url}")
    return problems

def main(argv):
    if not argv or argv[0] not in ("open", "closed"):
        sys.exit(__doc__)
    state = argv[0]
    if state == "open":
        if "--confirm-open" not in argv:
            sys.exit("Refusing to open: pass --confirm-open after completing docs/BETA-LAUNCH-CHECKLIST.md")
        problems = check_open_urls((BASE / "beta.html").read_text())
        if problems:
            sys.exit("Refusing to open: " + "; ".join(problems))
    for f in FILES:
        p = BASE / f
        p.write_text(apply_state(p.read_text(), state))
    print(f"Enrollment state set to {state.upper()} in {', '.join(FILES)}")

if __name__ == "__main__":
    main(sys.argv[1:])
