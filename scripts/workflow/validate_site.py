#!/usr/bin/env python3
"""
CountRights site validator. Checks a transformed site tree for correctness.

Usage: python3 validate_site.py <site_dir>
Exit code 0 = all good, 1 = problems found (printed).
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

SITE = sys.argv[1] if len(sys.argv) > 1 else "out"
DOMAIN = "https://countrights.com"
problems = []
info = {}


def read(p):
    raw = open(p, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


pages = []
for root, dirs, files in os.walk(SITE):
    for f in files:
        if f.endswith(".html"):
            pages.append(os.path.relpath(os.path.join(root, f), SITE).replace(os.sep, "/"))

info["pages"] = len(pages)
HONEYPOT_EXPECT = 0
for rel in sorted(pages):
    p = os.path.join(SITE, rel)
    html = read(p)
    prefix = DOMAIN + "/"
    if rel == "index.html":
        canonical = DOMAIN + "/"
    else:
        canonical = prefix + rel
    # canonical (resources/index.html may use the clean directory URL)
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if rel == "resources/index.html":
        accepted = {DOMAIN + "/resources/", DOMAIN + "/resources/index.html"}
    elif rel == "index.html":
        accepted = {DOMAIN + "/"}
    else:
        accepted = {prefix + rel}
    if not m:
        problems.append(f"{rel}: missing canonical")
    elif m.group(1) not in accepted:
        problems.append(f"{rel}: canonical mismatch -> {m.group(1)}")
    # title + description
    if not re.search(r"<title>[^<]+</title>", html):
        problems.append(f"{rel}: missing <title>")
    if 'name="description"' not in html:
        problems.append(f"{rel}: missing meta description")
    # GA4
    if "G-7ZVBSSK8VV" not in html:
        problems.append(f"{rel}: missing GA4")
    # JSON-LD validity
    for i, m in enumerate(re.finditer(r'<script\s+type="application/ld\+json"\s*>(.*?)</script>', html, re.S)):
        try:
            json.loads(m.group(1))
        except ValueError as e:
            problems.append(f"{rel}: JSON-LD block {i} INVALID: {e}")
    # honeypots in forms
    forms = len(re.findall(r'<form\b[^>]*formsubmit\.co[^>]*>', html))
    honey = len(re.findall(r'name="_honey"', html))
    HONEYPOT_EXPECT += forms
    if forms and honey != forms:
        problems.append(f"{rel}: {forms} forms but {honey} honeypots")
    # no vendor bootstrap refs
    if re.search(r'href="(\.\./)?vendor/bootstrap', html):
        problems.append(f"{rel}: vendor bootstrap still referenced")
    if re.search(r'src="(\.\./)?vendor/bootstrap', html):
        problems.append(f"{rel}: vendor bootstrap js still referenced")
    # jquery must be present and local
    if not re.search(r'src="(\.\./)?vendor/jquery/jquery\.min\.js"', html):
        problems.append(f"{rel}: local jquery missing")
    # accordions only on services
    if "accordions.js" in html and rel != "services.html":
        problems.append(f"{rel}: accordions.js still referenced")
    # no placeholder phone
    if "+1-000-000-0000" in html:
        problems.append(f"{rel}: placeholder phone still present")
    # email case: every email on the domain must be exactly lowercase
    for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]*countrights\.com", html):
        if e != e.lower():
            problems.append(f"{rel}: mixed-case email {e}")
            break
    # dead social links
    for icon in ("facebook", "twitter", "linkedin", "behance"):
        if re.search(r'<a\s+href="#">\s*<i[^>]*fa-' + icon, html):
            problems.append(f"{rel}: dead {icon} icon link")
    # CDN integrity present
    if "cdn.jsdelivr.net/npm/bootstrap" in html and 'integrity="sha384-' not in html:
        problems.append(f"{rel}: bootstrap CDN missing integrity")
    # og:image + twitter:card
    if "og:image" not in html:
        problems.append(f"{rel}: missing og:image")
    if "twitter:card" not in html:
        problems.append(f"{rel}: missing twitter:card")
    # preconnect
    if "fonts.gstatic.com" not in html:
        problems.append(f"{rel}: missing gstatic preconnect")
    # alt coverage on local images
    imgs = re.findall(r"<img\b[^>]*>", html)
    noalt = [t for t in imgs if "alt=" not in t.lower()]
    if noalt:
        problems.append(f"{rel}: {len(noalt)} img tags without alt")
    # lazy not on slider images
    for t in imgs:
        if "slide_0" in t and 'loading="lazy"' in t:
            problems.append(f"{rel}: lazy on slider image")
    # image files referenced exist
    for m2 in re.finditer(r'(?:src|href)="(\.\./)?(assets/images/[^"]+)"', html):
        target = os.path.join(SITE, m2.group(2))
        if not os.path.exists(target):
            problems.append(f"{rel}: missing image {m2.group(2)}")
    # internal .html links exist
    base_dir = os.path.dirname(rel)
    for m2 in re.finditer(r'href="((?:\.\./)?[A-Za-z0-9._/-]+\.html)(?:#[^"]*)?"', html):
        href = m2.group(1)
        if href.startswith("http"):
            continue
        resolved = os.path.normpath(os.path.join(base_dir, href)) if href.startswith("../") else (
            os.path.normpath(os.path.join(base_dir, href)) if base_dir else href)
        resolved = resolved.replace(os.sep, "/")
        if href.startswith("../"):
            resolved = resolved[3:] if resolved.startswith("../") else resolved
        if not os.path.exists(os.path.join(SITE, resolved)):
            problems.append(f"{rel}: broken internal link -> {href}")

info["forms_with_honeypot"] = HONEYPOT_EXPECT
# sitemap coverage
sm_path = os.path.join(SITE, "sitemap.xml")
if os.path.exists(sm_path):
    sm = read(sm_path)
    sm_urls = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    expected = set()
    for rel in pages:
        if rel == "404.html":
            continue
        expected.add(DOMAIN + ("/" if rel == "index.html" else "/" + rel))
    missing = expected - sm_urls
    extra = sm_urls - expected
    for u in sorted(missing):
        problems.append(f"sitemap missing: {u}")
    for u in sorted(extra):
        problems.append(f"sitemap extra: {u}")
    info["sitemap_urls"] = len(sm_urls)
else:
    problems.append("sitemap.xml missing")

# forbidden files
for bad in ("prepros-6.config", "vendor/bootstrap/css/bootstrap.min.css",
            "assets/fonts/fontawesome-webfont.woff2", ".github/workflows/pages-build-deployment.yml"):
    if os.path.exists(os.path.join(SITE, bad)):
        problems.append(f"forbidden file present: {bad}")

# fontawesome.css points at CDN
fa_path = os.path.join(SITE, "assets/css/fontawesome.css")
if os.path.exists(fa_path):
    fa = read(fa_path)
    if "../fonts/" in fa:
        problems.append("fontawesome.css still references local ../fonts/")
    if "cdnjs.cloudflare.com" not in fa:
        problems.append("fontawesome.css missing CDN font URLs")

# CNAME + verification file
if not os.path.exists(os.path.join(SITE, "CNAME")):
    problems.append("CNAME missing")
else:
    c = read(os.path.join(SITE, "CNAME")).strip()
    if c != "countrights.com":
        problems.append(f"CNAME wrong: {c}")
vf = "dc4d7027532e4e11be04d4e65569a430.txt"
if os.path.exists(os.path.join(SITE, vf)):
    if read(os.path.join(SITE, vf)).strip() != vf.replace(".txt", ""):
        problems.append("verification file content wrong")
else:
    problems.append("IndexNow verification file missing")

print(json.dumps(info, indent=2))
if problems:
    print(f"\nPROBLEMS ({len(problems)}):")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("\nALL CHECKS PASSED")
