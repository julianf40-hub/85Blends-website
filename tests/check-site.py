"""Dependency-free static checks, including exact preservation of legal document text."""
from datetime import timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import hashlib
import importlib.util
import json
import os
import re
import subprocess

BASE = Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]; self.refs=[]; self.h1=0; self.json_scripts=[]; self.in_json=False; self.buffer=""
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if "id" in attrs: self.ids.append(attrs["id"])
        if tag == "h1": self.h1 += 1
        for attr in ("href", "src"):
            if attr in attrs: self.refs.append(attrs[attr])
        if tag=="script" and attrs.get("type")=="application/ld+json": self.in_json=True; self.buffer=""
        if tag=="img": assert "alt" in attrs, "Missing image alt"
    def handle_data(self,data):
        if self.in_json: self.buffer += data
    def handle_endtag(self,tag):
        if tag=="script" and self.in_json:
            self.json_scripts.append(json.loads(self.buffer)); self.in_json=False

pages={}
shells=[]
for file in sorted(BASE.glob("*.html")):
    source=file.read_text()
    doc=Page(); doc.feed(source); pages[file.name]=doc
    header=re.search(r'<header[\s\S]*?</header>',source).group()
    footer=re.search(r'<footer[\s\S]*?</footer>',source).group()
    shells.append((re.sub(r' aria-current="page"','',header),footer))
    assert doc.h1==1, (file.name, "h1 count", doc.h1)
    assert len(doc.ids)==len(set(doc.ids)), (file.name,"duplicate id")
    assert "main-content" in doc.ids
    assert "mobile-navigation" in doc.ids
assert len(pages)==11
assert all(shell==shells[0] for shell in shells), "Shared header/footer drift"
for name,doc in pages.items():
    for ref in doc.refs:
        url=urlsplit(ref)
        if url.scheme or url.netloc: continue
        path=unquote(url.path)
        target=BASE/(path.lstrip("/") or name) if path else BASE/name
        if path=="/": target=BASE/"index.html"
        if not target.exists() and target.with_suffix(".html").exists(): target=target.with_suffix(".html")  # extensionless Pages URL
        assert target.exists(), (name,"missing local target",ref)
        if url.fragment and target.suffix==".html":
            assert url.fragment in pages[target.name].ids,(name,"missing fragment",ref)

class Text(HTMLParser):
    def __init__(self): super().__init__(); self.text=[]
    def handle_data(self,data): self.text.append(data)
def legal_text(html):
    start=html.index('<section class="')
    # Original main contains one legal card; refreshed main contains one legal-body.
    if '<section class="legal-body">' in html: start=html.index('<section class="legal-body">')
    else: start=html.index('<section class="card">',html.index("<main>"))
    end=html.index("</section>",start)
    parser=Text(); parser.feed(html[start:end]); return " ".join(" ".join(parser.text).split())
# Compare Terms to the repository baseline, or use the normalized text from
# 59886d9 when running in an exported source archive without Git metadata.
after = legal_text((BASE / "terms.html").read_text())
if (BASE / ".git").exists():
    before = subprocess.check_output(["git", "show", "origin/main:terms.html"], cwd=BASE, text=True)
    assert legal_text(before) == after, "Terms text changed"
else:
    expected = "3c33ab31076cb1fcb371f7b71b0b5a6417f71121251c7060f72b235b62da5c75"
    assert hashlib.sha256(after.encode()).hexdigest() == expected, "Terms text changed"
privacy=(BASE/"privacy.html").read_text()
deletion=(BASE/"data-deletion.html").read_text()
support=(BASE/"support.html").read_text()
for required in ('Last updated: December 20, 2026', 'App Tracking Transparency', 'iOS 2.4.2 and later', 'does not attach your GPS coordinates', 'Subscription event records', 'previously saved station notes', 'does not have direct access', 'not deleted automatically', 'does not sell your personal information for money', 'targeted advertising', 'last connected from', 'location services', 'id="policy-13"', 'Supabase', 'Android', 'iCloud', '/data-deletion.html', 'RevenueCat', 'even if you never buy anything', 'Refer &amp; Earn', 'Purchase records ID', 'Starting with Android version 0.1.2', 'id="policy-beta-waitlist"', 'We do not sell your information or use it for marketing', 'within 30 days', 'within 7 days', 'does not store your typed search history', 'iOS 2.4.1 and later', 'Earlier iOS versions', 'up to about 7 days', 'approximately 24 hours', 'iOS usage events', 'rounded to about 110 metres', 'tester Google Group'):
    assert required in privacy, ("privacy disclosure missing", required)
for forbidden in ('does not sell your personal information to anyone', 'which come from the store', 'does not request Apple', 'never provides your location', 'kept for one day', 'cannot read your private iCloud'):
    assert forbidden not in privacy, ("privacy stale claim", forbidden)
for required in ("Request data deletion", "85Blends Data Deletion Request", "support@85blends.app", "Android", "iPhone", "no universal automatic 90-day", 'id="request"', 'id="scope"', 'id="purchases"', 'Android starting with version 0.1.2', 'Purchase records ID', 'even if you never make a purchase', 'does <strong>not</strong> cancel an active subscription'):
    assert required in deletion, ("data-deletion page missing", required)
assert '/data-deletion.html' in support, "Support must link to data deletion"
for name in ("support.html", "data-deletion.html"):
    for section in ("policy-13", "policy-beta-waitlist"):
        assert f"/privacy.html#{section}" in pages[name].refs, (name, "missing policy link", section)
for required in ("iOS usage events", "Refer &amp; Earn", "subscription event records", "within 7 days",
                 "within 30 days", "does not automatically delete your waitlist entry"):
    assert required in deletion, ("missing deletion instructions", required)
android=(BASE/"android.html").read_text()
assert "not publicly available on Google Play yet" in android, "Android page must state its release status"
assert "Google Play closed beta" in android
assert re.search(r'aria-current="step">Closed beta</li>\s*<li>Public release</li>', android)
assert "Maintenance reminders" in android
assert "no Google Play download link" not in android, "confusing wording"
assert "https://www.instagram.com/85blendsapp/" in android
for file in ("index.html","features.html","about.html","whats-new.html"):
    source=(BASE/file).read_text()
    assert "Price Alerts are planned" not in source, (file,"stale Price Alerts promise")
    assert "public App Store version is currently 2.3.2" not in source, (file,"stale release claim")
    assert "Ad-free experience" not in source and "ad-free experience" not in source, (file,"ad-free claim: use \"No Google ads on iOS\"")
    assert "/android.html" in source, (file,"missing Android entry")
sitemap=(BASE/"sitemap.xml").read_text()
assert "https://85blends.app/android.html" in sitemap, "Android page missing from sitemap"


home=(BASE/"index.html").read_text()
for schema in pages["index.html"].json_scripts:
    if schema.get("@type") != "FAQPage": continue
    for entry in schema["mainEntity"]:
        match=re.search(r'<summary>'+re.escape(entry['name'])+r'</summary>\s*<p>([\s\S]*?)</p>',home)
        assert match, ("FAQ not visible",entry['name'])
        text=Text(); text.feed(match.group(1))
        assert " ".join("".join(text.text).split())==entry['acceptedAnswer']['text'],("FAQ schema drift",entry['name'])

print("PASS: 11 pages, single h1, unique IDs, local files/anchors, image alt, valid structured data.")
print("PASS: Terms text preserved; privacy/data-deletion content and support link validated.")
print("PASS: Shared header/footer match on all pages; FAQ structured data matches visible answers.")

# ---- Android enrollment ----
spec = importlib.util.spec_from_file_location("setbeta", BASE / "scripts" / "set-beta-state.py")
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)
EXPECT = os.environ.get("BETA_EXPECT_STATE", "closed")
assert EXPECT in ("open", "closed")
ENROLL = (sb.FORM_URL, sb.GROUP_URL, sb.PLAY_URL)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class Visible(HTMLParser):
    """Read actions and copy outside hidden elements, scripts and metadata."""
    def __init__(self, html):
        super().__init__()
        self.hidden = []
        self.hrefs = []
        self.gold = []
        self.h1 = 0
        self.text = []
        self.in_main = False
        self.feed(html)
        self.copy = " ".join(" ".join(self.text).split())

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        a = dict(attrs)
        self.hidden.append("hidden" in a or tag in ("head", "noscript", "script", "style"))
        if any(self.hidden):
            return
        if tag == "main":
            self.in_main = True
        if tag == "h1":
            self.h1 += 1
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
            if self.in_main and "gold" in (a.get("class") or "").split():
                self.gold.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        if tag not in VOID and self.hidden:
            self.hidden.pop()

    def handle_data(self, data):
        if not any(self.hidden):
            self.text.append(data)


def enrollment_links(hrefs):
    return [h for h in hrefs if any(site in h for site in
            ("docs.google.com/forms", "forms.gle/", "groups.google.com/", "play.google.com/"))]


# A shared head (including JSON-LD) must stay accurate when the waitlist pauses.
STALE = (r"sign-?ups are still closed", r"closed beta (?:is )?planned", r"planned before launch",
         r"working toward an android closed beta", r"\bnot (?:yet )?on google play\b",
         r"when google play closed testing opens", r"\bdm us\b", r"undergoing private device testing",
         r"complimentary pro through", r"beta plans", r"launch and beta information")
INVITE = re.compile(r"\bjoin (?:our |the |android |wave 1 )*(?:waitlist|closed test|beta group)"
                    r"|waitlist is open|complimentary pro|wave 1 is open", re.I)
for name, page in pages.items():
    html = (BASE / name).read_text()
    flat = " ".join(html.replace("’", "'").lower().split())
    for pattern in STALE:
        assert re.search(pattern, flat) is None, (name, "stale Android enrollment claim", pattern)
    if name != "beta.html":
        assert not enrollment_links(page.refs), (name, "enrollment links belong on /beta only")
    if name in sb.FILES:
        assert not INVITE.search(flat.split("</head>")[0]), (name, "enrollment in fixed metadata")

# Check the shipped state and simulate both alternatives without changing any files.
opened, closed = {}, {}
for name in sb.FILES:
    html = (BASE / name).read_text()
    problems = sb.check_state(html, EXPECT)
    assert not problems, (name, f"expected {EXPECT.upper()} on disk", problems)
    for state, result in (("open", opened), ("closed", closed)):
        rendered = sb.apply_state(html, state)
        assert not sb.check_state(rendered, state), (name, state, "inconsistent switch")
        assert sb.apply_state(rendered, EXPECT) == html, (name, "switch must be reversible")
        result[name] = Visible(rendered)
        assert result[name].h1 == 1, (name, state, "visible h1 count")
    assert not INVITE.search(closed[name].copy), (name, "paused waitlist still invites sign-ups")
    assert not enrollment_links(closed[name].hrefs), (name, "enrollment link visible while paused")
    assert "/beta#steps-title" not in closed[name].hrefs, (name, "link to hidden invitation steps")

beta = (BASE / "beta.html").read_text()
assert not sb.check_open_urls(beta)
assert enrollment_links(pages["beta.html"].refs) == list(ENROLL), "Unexpected or duplicate enrollment URL"
bo, bc = opened["beta.html"], closed["beta.html"]
assert enrollment_links(bo.hrefs) == list(ENROLL), "Show the form, group and Play opt-in exactly once"
assert "#steps-title" in bo.hrefs and "#steps-title" not in bc.hrefs
for needle in ("The waitlist is paused", "Follow @85blendsapp", "Invited drivers are still testing"):
    assert needle in bc.copy and needle not in bo.copy, ("paused /beta copy", needle)
for needle in ("Wave 1 is invite-only", "Already received your invitation?", "Join the Beta Group",
               "Join on Google Play", "same Google account", "Open in Chrome", "not eligible",
               "Complimentary Pro until January 31, 2027", "No payment, no subscription",
               "United States only · Android 10 or newer", "How we handle waitlist answers",
               "doesn’t guarantee an invitation"):
    assert needle in bo.copy and needle not in bc.copy, ("open /beta copy", needle)
for needle in ("at least 14 consecutive days", "voluntary", "leave at any time"):
    assert needle in bo.copy, ("participation terms", needle)
assert "official android screenshots" not in beta.lower() and "screenshots will be added" not in beta.lower()
assert re.search(r"90[- ]day|\b\d+ days|15–30", beta + android) is None, "No fixed Pro duration"
assert 'rel="canonical" href="https://85blends.app/beta"' in beta
assert 'og:url" content="https://85blends.app/beta"' in beta
for url in ("https://apps.apple.com/us/app/85blends/id6762037468", "https://www.instagram.com/85blendsapp/",
            "/privacy.html", "/support.html", "/privacy.html#policy-beta-waitlist"):
    assert url in pages["beta.html"].refs, ("beta link missing", url)

# Test the boundary deterministically even when the offer is hidden. Only a
# build that displays the benefit must still be within the approved period.
assert not sb.check_offer(beta, sb.PRO_END_UTC - timedelta(microseconds=1))
assert sb.check_offer(beta, sb.PRO_END_UTC), "Expired benefit passed at cutoff"
if EXPECT == "open":
    assert not sb.check_offer(beta), sb.check_offer(beta)

for name, open_copy, closed_copy in (
    ("index.html", "The Wave 1 waitlist is open", "Beta sign-ups are currently closed."),
    ("support.html", "Yes, by invitation.", "Not right now."),
    ("android.html", "Wave 1 is invite-only.", "paused new sign-ups"),
):
    assert open_copy in opened[name].copy and open_copy not in closed[name].copy, (name, open_copy)
    assert closed_copy in closed[name].copy and closed_copy not in opened[name].copy, (name, closed_copy)
    assert "/beta" in opened[name].hrefs, (name, "OPEN needs a direct /beta link")
assert "same Google account" in opened["support.html"].copy, "Support must explain the same-account rule"
assert "/beta" not in closed["index.html"].hrefs, "Paused home still links to the Android waitlist"
ao, ac = opened["android.html"], closed["android.html"]
assert ao.gold and ao.gold[0] == "/beta", "Open Android overview needs a primary waitlist action"
assert ac.gold and ac.gold[0] == "https://www.instagram.com/85blendsapp/", "Paused overview needs updates"
assert "/beta#steps-title" in ao.hrefs and "Join the waitlist" in ao.copy
assert "United States only · Android 10 or newer" in ao.copy and "United States only" not in ac.copy
for view in (ao, ac):
    assert "Follow Android updates" in view.copy
    assert "/privacy.html" in view.hrefs and "/support.html" in view.hrefs
for ref in re.findall(r'src="([^"]+)"', beta + android):
    if "android" not in ref.lower():
        assert not re.search(r'(calculator|stations|pump|garage|fuel-log|reminders)-(screen|hero)|iphone|ios-', ref, re.I), ("iOS imagery on Android page", ref)
print(f"PASS: Android enrollment on all four pages in both states (on disk {EXPECT.upper()}).")
print("PASS: Paused state hides enrollment, metadata stays neutral and Pro expiry is enforced for open builds.")
