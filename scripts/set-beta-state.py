#!/usr/bin/env python3
"""Switch the Android beta enrollment state for beta.html, android.html, index.html and support.html.

  python3 scripts/set-beta-state.py closed
  python3 scripts/set-beta-state.py open --confirm-open

Elements marked data-state="open"|"closed" are shown/hidden with the `hidden`
attribute, so the closed state exposes no actionable enrollment links.
Opening requires --confirm-open, the three approved URLs and a current tester
offer. This script never changes Google Forms, Google Groups or Play settings.
"""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FILES = ("beta.html", "android.html", "index.html", "support.html")
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSeOms9RxIt9rcM4zTHnVh5uGf1qxz3UK9eunAtO_0C7RnkKkQ/viewform"
GROUP_URL = "https://groups.google.com/g/85blends-android-beta"
PLAY_URL = "https://play.google.com/apps/testing/com.eightyfiveblends.android"
PRO_END_UTC = datetime(2027, 2, 1, tzinfo=timezone.utc)
PRO_DATE = '<time datetime="2027-01-31">January 31, 2027</time>'
BODY = re.compile(r'(<body\b[^<>]*?\sdata-beta=")(open|closed)"')
TAG = re.compile(r'<[a-zA-Z][^<>]*\bdata-state="(open|closed)"[^<>]*>')

def apply_state(html, state):
    assert state in ("open", "closed")
    def fix(m):
        tag = re.sub(r'\s+hidden(?=[\s>])', '', m.group(0))
        if m.group(1) != state:
            tag = tag[:-1] + ' hidden>'
        return tag
    html = TAG.sub(fix, html)
    return BODY.sub(lambda m: f'{m.group(1)}{state}"', html, count=1)

def current_state(html):
    match = BODY.search(html)
    return match.group(2) if match else None

def check_state(html, state):
    """Return a list of problems (empty = consistent)."""
    problems = []
    if current_state(html) != state:
        problems.append(f"body data-beta is not {state}")
    if {m.group(1) for m in TAG.finditer(html)} != {"open", "closed"}:
        problems.append("expected both open and closed content")
    for m in TAG.finditer(html):
        hidden = bool(re.search(r'\shidden[\s>]', m.group(0)))
        if hidden != (m.group(1) != state):
            problems.append(f"{m.group(0)[:60]} wrongly {'hidden' if hidden else 'visible'} in {state} state")
    return problems

def check_open_urls(html):
    problems = []
    for url in (FORM_URL, GROUP_URL, PLAY_URL):
        if html.count(f'href="{url}"') != 1:
            problems.append(f"expected exactly one enrollment link to {url}")
    return problems

def check_offer(html, now=None):
    """Fail an OPEN build after the approved Android tester benefit ends."""
    if html.count(PRO_DATE) != 1:
        return ["confirm the displayed Pro date matches the approved Android offer"]
    if (now or datetime.now(timezone.utc)) >= PRO_END_UTC:
        return ["the tester Pro offer expired. Review beta.html and the Android entitlement before reopening"]
    return []

def main(argv):
    if not argv or argv[0] not in ("open", "closed"):
        sys.exit(__doc__)
    state = argv[0]
    if state == "open" and "--confirm-open" not in argv:
        sys.exit("Refusing to open: pass --confirm-open after completing docs/BETA-LAUNCH-CHECKLIST.md")
    # Validate all four pages before writing any of them.
    updated = {}
    for name in FILES:
        path = BASE / name
        html = apply_state(path.read_text(), state)
        problems = check_state(html, state)
        if name == "beta.html" and state == "open":
            problems += check_open_urls(html) + check_offer(html)
        if problems:
            sys.exit(f"Refusing to update {name}: " + "; ".join(problems))
        updated[path] = html
    for path, html in updated.items():
        path.write_text(html)
    print(f"Enrollment state set to {state.upper()} in {', '.join(FILES)}")

if __name__ == "__main__":
    main(sys.argv[1:])
