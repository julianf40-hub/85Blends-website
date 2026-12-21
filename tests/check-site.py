"""Dependency-free static checks, including exact preservation of legal document text."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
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
# Terms text must remain unchanged; Privacy is intentionally updated for Android and data deletion.
before=subprocess.check_output(["git","show","origin/main:terms.html"],cwd=BASE,text=True)
after=(BASE/"terms.html").read_text()
assert legal_text(before)==legal_text(after),("terms.html","legal text changed")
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
android=(BASE/"android.html").read_text()
assert "not publicly available on Google Play yet" in android, "Android page must state its release status"
assert "Android · in active development" in android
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

# ---- /beta enrollment: both states validated without weakening either ----
import importlib.util
spec=importlib.util.spec_from_file_location("setbeta",BASE/"scripts"/"set-beta-state.py"); sb=importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
beta=(BASE/"beta.html").read_text()
import os
EXPECT=os.environ.get("BETA_EXPECT_STATE","closed")  # an authorized OPEN deployment runs: BETA_EXPECT_STATE=open python3 tests/check-site.py
assert EXPECT in ("open","closed")
assert sb.current_state(beta)==EXPECT and sb.current_state(android)==EXPECT, f"committed state must be {EXPECT.upper()} (default CLOSED)"
assert not sb.check_state(beta,EXPECT) and not sb.check_state(android,EXPECT),"on-disk state inconsistent"
assert sb.current_state(home)==EXPECT and sb.current_state(support)==EXPECT, f"homepage and support state must also be {EXPECT.upper()}"
assert not sb.check_state(home,EXPECT) and not sb.check_state(support,EXPECT),"homepage/support on-disk state inconsistent"
if EXPECT=="open": assert not sb.check_open_urls(beta),"OPEN requires exact approved enrollment URLs"
# Both states are always validated from normalized renders, so OPEN deployment loses no checks.
beta_disk,android_disk=beta,android
beta=sb.apply_state(beta_disk,"closed"); android=sb.apply_state(android_disk,"closed")
VOID={"br","img","meta","link","input","hr","source","wbr"}
class Visible(HTMLParser):
    """Collects hrefs and text that are not inside a [hidden] element/noscript."""
    def __init__(self): super().__init__(); self.stack=[]; self.hrefs=[]; self.text=[]; self.h1=0
    def handle_starttag(self,tag,attrs):
        if tag in VOID: return
        a=dict(attrs); self.stack.append(("hidden" in a) or tag in ("noscript","script","style"))
        if not any(self.stack):
            if tag=="a" and a.get("href"): self.hrefs.append(a["href"])
            if tag=="h1": self.h1+=1
    def handle_endtag(self,tag):
        if tag not in VOID and self.stack: self.stack.pop()
    def handle_data(self,d):
        if not any(self.stack): self.text.append(d)
def visible(html):
    v=Visible(); v.feed(html); return v
ENROLL=(sb.GROUP_URL,sb.PLAY_URL)
for name,html in (("beta.html",beta),("android.html",android)):
    assert not sb.check_state(html,"closed"),(name,sb.check_state(html,"closed"))
    # CLOSED: nothing actionable for enrollment is visible, and the open-only copy is hidden.
    v=visible(html)
    assert not any(h in ENROLL or "groups.google.com" in h or "play.google.com" in h for h in v.hrefs),(name,"enrollment link visible while CLOSED")
    opened=sb.apply_state(html,"open")
    assert not sb.check_state(opened,"open"),(name,"open state inconsistent")
    assert sb.apply_state(opened,"closed")==html,(name,"state switch is not reversible")
    vo=visible(opened); assert vo.h1==1 or name=="android.html",(name,"visible h1 count",vo.h1)
    d=Page(); d.feed(opened); assert d.h1==1 and len(d.ids)==len(set(d.ids)),(name,"open state structure")
beta_open=sb.apply_state(beta,"open"); vo=visible(beta_open); vc=visible(beta)
assert not sb.check_open_urls(beta_open) and not sb.check_open_urls(beta)
assert all(u in vo.hrefs for u in ENROLL),"OPEN must show both enrollment buttons"
assert vo.hrefs.count(sb.GROUP_URL)==1 and vo.hrefs.count(sb.PLAY_URL)==1
text_c=" ".join(" ".join(vc.text).split()); text_o=" ".join(" ".join(vo.text).split())
for needle in ("coming soon","Follow @85blendsapp","not yet open"): assert needle.lower() in text_c.lower(),("closed copy",needle)
for needle in ("Join the Beta Group","Join on Google Play","same Google account","Open in Chrome","not eligible","Android 10","United States","Complimentary Pro"): assert needle in text_o,("open copy",needle)
assert "Join the Beta Group" not in text_c and "Join on Google Play" not in text_c
assert "official Android screenshots" not in beta.lower() and "screenshots will be added" not in beta.lower()
assert re.search(r'90[- ]day|\b\d+ days|15–30',beta+android) is None, "no Pro duration may be promised"
assert 'rel="canonical" href="https://85blends.app/beta"' in beta and 'og:url" content="https://85blends.app/beta"' in beta
for url in ("https://apps.apple.com/us/app/85blends/id6762037468","https://www.instagram.com/85blendsapp/","/privacy.html","/support.html"): assert url in beta, ("beta link missing",url)
assert 'href="/privacy.html">Privacy &amp; data handling' in android and "/support.html" in android, "android privacy/support access"
ao=visible(sb.apply_state(android,"open")); ac=visible(android)
assert "Private beta testing is underway. External enrollment is not yet open." in " ".join(" ".join(ac.text).split())
assert "Join our closed beta through the enrollment page." in " ".join(" ".join(ao.text).split())
assert "Join our closed beta through the enrollment page." not in " ".join(" ".join(ac.text).split())
# Any screenshot actually referenced must exist and carry alt text (checked generically above); no iOS art may be used for Android.
for ref in re.findall(r'src="([^"]+)"',beta+android):
    assert not re.search(r'(calculator|stations|pump|garage|fuel-log|reminders)-(screen|hero)',ref),("iOS imagery on Android page",ref)
print(f"PASS: /beta and Android page validated in CLOSED and OPEN states (committed: {EXPECT.upper()}); closed exposes no enrollment links.")
# ---- Site-wide Android enrollment consistency: stale claims in visible text, metadata and JSON-LD, in OPEN and CLOSED states ----
STALE=(r"sign-?ups are still closed", r"closed beta (?:is )?planned", r"planned before launch", r"working toward an android closed beta",
       r"\bnot (?:yet )?on google play\b", r"when google play closed testing opens", r"\bdm us\b", r"undergoing private device testing",
       r"complimentary pro through", r"beta plans", r"launch and beta information")
ENROLL_ALL=(sb.FORM_URL,sb.GROUP_URL,sb.PLAY_URL)
def renders(name):
    disk=(BASE/name).read_text()
    if name not in sb.FILES: return (("published",disk),)
    return (("open",sb.apply_state(disk,"open")),("closed",sb.apply_state(disk,"closed")))
for name in pages:
    for state,html in renders(name):
        flat=" ".join(html.replace("’","'").lower().split())
        for pattern in STALE:
            assert re.search(pattern,flat) is None,(name,state,"stale Android enrollment claim",pattern)
        if name!="beta.html":
            assert not any(u in html for u in ENROLL_ALL) and "docs.google.com/forms" not in html,(name,"enrollment links belong on /beta only")
def flat_text(v): return " ".join(" ".join(v.text).split())
beta_disk6=(BASE/"beta.html").read_text()
bo=visible(sb.apply_state(beta_disk6,"open")); bc=visible(sb.apply_state(beta_disk6,"closed"))
for u in ENROLL_ALL:
    assert bo.hrefs.count(u)==1,("OPEN /beta must show exactly one link to",u)
    assert u not in bc.hrefs,("CLOSED /beta must not show",u)
assert not any("docs.google.com/forms" in h for h in bc.hrefs),"CLOSED /beta shows a Form link"
for needle in ("Already received your invitation?","Complimentary Pro until January 31, 2027","no payment, no subscription","United States only · Android 10 or newer","at least 14 consecutive days","voluntary","Open in Chrome","How we handle waitlist answers"):
    assert needle in flat_text(bo),("open /beta copy",needle)
assert "Already received your invitation?" not in flat_text(bc)
for name,open_needle,closed_needle in (("index.html","The Wave 1 waitlist is open","Beta sign-ups are currently closed."),("support.html","Yes, by invitation.","Not right now.")):
    disk=(BASE/name).read_text()
    vo6=visible(sb.apply_state(disk,"open")); vc6=visible(sb.apply_state(disk,"closed"))
    o=flat_text(vo6); c=flat_text(vc6)
    assert open_needle in o and open_needle not in c,(name,"open copy",open_needle)
    assert closed_needle in c and closed_needle not in o,(name,"closed copy",closed_needle)
    assert "/beta" in vo6.hrefs,(name,"OPEN needs a direct /beta link")
    assert "waitlist is open" not in c.lower() and "join the waitlist" not in c.lower(),(name,"CLOSED state still invites sign-ups")
assert "same Google account" in flat_text(visible(sb.apply_state(support,"open"))),"support OPEN must explain the same-account rule"
class Gold(Visible):
    """Visible links styled as the primary (gold) action, in page order."""
    def __init__(self): super().__init__(); self.gold=[]
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        a=dict(attrs)
        if tag=="a" and "gold" in (a.get("class") or "").split() and not any(self.stack): self.gold.append(a.get("href"))
def gold(html):
    g=Gold(); g.feed(html); return g.gold
android_disk6=(BASE/"android.html").read_text()
go=gold(sb.apply_state(android_disk6,"open")); gc=gold(sb.apply_state(android_disk6,"closed"))
assert go and go[0]=="/beta",("OPEN Android overview: Join the waitlist must be the primary gold action",go)
assert gc and gc[0]=="https://www.instagram.com/85blendsapp/",("CLOSED Android overview: Follow Android updates stays primary",gc)
ao6=flat_text(visible(sb.apply_state(android_disk6,"open"))); ac6=flat_text(visible(sb.apply_state(android_disk6,"closed")))
assert "Join the waitlist →" in ao6 and "Follow Android updates" in ao6 and "United States only · Android 10 or newer" in ao6
assert "Join the waitlist" not in ac6 and "United States only" not in ac6
print("PASS: site-wide Android enrollment consistency: no stale claims in pages, metadata or JSON-LD (OPEN and CLOSED); Form, Group and Play links only on /beta, exactly one each when OPEN and none when CLOSED; homepage, support and Android overview validated in both states.")
