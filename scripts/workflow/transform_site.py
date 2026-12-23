#!/usr/bin/env python3
"""
CountRights site sync + optimization transformer.

Copies the source site repository and applies source-level fixes to every
page. Pure stdlib (no external deps) so it can run inside GitHub Actions.

Usage: python3 transform_site.py <source_dir> <output_dir>

Fixes applied (all crawler-visible, in the HTML source itself):
  1. Bootstrap 4.1.3 CSS/JS -> jsDelivr CDN (byte-identical builds, SRI pinned)
  2. Unused 486 KB jQuery UI bundle removed everywhere except services.html
  3. Formspam honeypot (_honey) injected into every Formsubmit form
  4. Dead social links fixed (Facebook/X/LinkedIn), dead Behance links removed
  5. Email case unified to contact@countrights.com (mailto, text, schema)
  6. Placeholder phone +1-000-000-0000 removed from JSON-LD
  7. AccountingService schema enriched (image, logo, sameAs, hours, catalog)
  8. Article schema ensured author/publisher/image
  9. Head fallbacks: og:image, twitter:card, preconnects, site verification
 10. Images: loading=lazy + decoding=async (below-fold), alt text audit
 11. fontawesome.css fonts -> cdnjs 4.3.0 (byte-identical fonts)
 12. Complete sitemap.xml regenerated (all pages)
"""
import json
import os
import re
import shutil
import sys
from datetime import date

SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "out"

DOMAIN = "https://countrights.com"
BS_CSS = ("https://cdn.jsdelivr.net/npm/bootstrap@4.1.3/dist/css/bootstrap.min.css",
          "sha384-MCw98/SFnGE8fJT3GXwEOngsV7Zt27NXFoaoApmYm81iuXoPkFOJwJ8ERdknLPMO")
BS_JS = ("https://cdn.jsdelivr.net/npm/bootstrap@4.1.3/dist/js/bootstrap.bundle.min.js",
         "sha384-pjaaA8dDz/5BgdFUPX6M/9SUZv4d12SUPF0axWc+VRZkx5xU3daN+lYb49+Ax+Tl")
FA_FONT = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.3.0/fonts"
FB_URL = "https://www.facebook.com/countrights"
X_URL = "https://x.com/CountRights"
LI_URL = "https://www.linkedin.com/company/countrights"
CLUTCH_URL = "https://clutch.co/profile/countrights"
HERO_IMG = DOMAIN + "/assets/images/small-business-bookkeeping-hero.webp"
LOGO_IMG = DOMAIN + "/assets/images/logo.png"
SITE_VERIFICATION = "Up9Oj87l5IaU2YVB5YDyFdUg1VwGkJgNL1qGEQaI08"

OFFERS = [
    ("Outsourced Bookkeeping & Accounting", "/outsourced-bookkeeping-accounting.html"),
    ("Monthly Bookkeeping Services", "/monthly-bookkeeping-services.html"),
    ("Catch-Up Bookkeeping & Clean-Up", "/catch-up-bookkeeping-services.html"),
    ("Payroll Services", "/payroll-services.html"),
    ("Accounts Payable & Receivable", "/accounts-payable-receivable.html"),
    ("Forensic Accounting Support", "/forensic-accounting.html"),
    ("Accounting Software Migration", "/accounting-software-migration.html"),
    ("QuickBooks Online Setup & Support", "/quickbooks-online.html"),
    ("QuickBooks Desktop Support", "/quickbooks-desktop.html"),
]

stats = {"pages": 0, "honeypots": 0, "jsonld_fixed": 0, "jsonld_repaired": 0,
         "phones_removed": 0, "dead_links_fixed": 0, "behance_removed": 0,
         "lazy_added": 0, "alt_added": 0, "cdn_swaps": 0, "accordion_removed": 0,
         "head_fallbacks": 0, "email_fixed": 0, "canonical_fixed": 0,
         "root_links_fixed": 0, "overrides": 0}

# Root pages whose relative links inside /resources/ must gain the ../ prefix
ROOT_PAGES = {
    "services.html", "pricing.html", "contact.html", "about.html",
    "privacy-policy.html", "terms-of-service.html",
    "accounting-software-migration.html", "accounts-payable-receivable.html",
    "catch-up-bookkeeping-services.html", "forensic-accounting.html",
    "monthly-bookkeeping-services.html", "outsourced-bookkeeping-accounting.html",
    "payroll-services.html", "quickbooks-desktop.html", "quickbooks-online.html",
    "accountedge-to-quickbooks.html", "freshbooks-to-quickbooks.html",
    "netsuite-to-quickbooks.html", "sage-100-to-quickbooks.html",
    "sage-300-to-quickbooks.html", "sage-50-to-quickbooks.html",
    "sage-intacct-to-quickbooks.html", "sage-to-quickbooks.html",
    "wave-to-quickbooks.html", "xero-to-quickbooks.html",
    "zoho-books-to-quickbooks.html",
}
OVERRIDES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overrides")

HONEYPOT = ('\n                <div style="position:absolute;left:-9999px;top:-9999px;" aria-hidden="true">'
            '<input type="text" name="_honey" value="" tabindex="-1" autocomplete="off">'
            '</div>')


def read(path):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8", newline="").write(text)


def copy_tree():
    """Copy everything except: .git, prepros-6.config, .github, vendor (minus jquery.min.js),
    assets/fonts (fonts moved to CDN), assets/js/accordions.js kept (used by services.html)."""
    skip_dirs = {".git", ".github"}
    for root, dirs, files in os.walk(SRC):
        rel = os.path.relpath(root, SRC).replace(os.sep, "/")
        parts = set(rel.split("/")) if rel != "." else set()
        if parts & skip_dirs:
            dirs[:] = []
            continue
        if rel == "assets/fonts":
            dirs[:] = []
            continue  # fonts moved to CDN (byte-identical), skip binary fonts
        dirs[:] = [d for d in dirs if d not in skip_dirs and d != "fonts"]
        for f in files:
            src = os.path.join(root, f)
            dst = os.path.join(OUT, rel, f) if rel != "." else os.path.join(OUT, f)
            name = f
            if name == "prepros-6.config":
                continue
            if rel.startswith("vendor") and name != "jquery.min.js":
                continue
            if name in ("robots.txt", "README.md"):
                continue  # authored fresh, pushed separately
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)


def fix_fontawesome_css(text):
    return re.sub(
        r"url\('\.\./fonts/(fontawesome-webfont\.(?:eot|woff2|woff|ttf|svg))(\?[^)]*)?'\)",
        r"url('" + FA_FONT + r"/\1\2')",
        text)


def fix_emails(text):
    new, n = re.subn(r"contact\s*@\s*countrights\.com", "contact@countrights.com", text, flags=re.I)
    stats["email_fixed"] += n
    return new


def fix_dead_links(text):
    # dead facebook icon -> real page
    text, n1 = re.subn(r'(<a\s+)href="#"([^>]*>\s*<i[^>]*class="[^"]*fa-facebook[^"]*")',
                       r'\1href="' + FB_URL + r'"\2', text)
    # dead twitter icon -> real X profile
    text, n2 = re.subn(r'(<a\s+)href="#"([^>]*>\s*<i[^>]*class="[^"]*fa-twitter[^"]*")',
                       r'\1href="' + X_URL + r'"\2', text)
    # dead linkedin icon -> real company page
    text, n3 = re.subn(r'(<a\s+)href="#"([^>]*>\s*<i[^>]*class="[^"]*fa-linkedin[^"]*")',
                       r'\1href="' + LI_URL + r'"\2', text)
    # dead behance icon -> remove whole list item (no real profile exists)
    text, n4 = re.subn(r'<li>\s*<a\s+href="#">\s*<i[^>]*class="[^"]*fa-behance[^"]*"[^>]*>\s*</i>\s*</a>\s*</li>\s*',
                       "", text)
    # hours line: strip dead href, keep visible text
    text, n5 = re.subn(r'(<a\s+)href="#"([^>]*>\s*<i[^>]*class="[^"]*fa-clock-o[^"]*")',
                       r"\1\2", text)
    stats["dead_links_fixed"] += n1 + n2 + n3
    stats["behance_removed"] += n4
    return text


def add_honeypots(text):
    def _add(m):
        stats["honeypots"] += 1
        return m.group(0) + HONEYPOT
    return re.sub(r'<form\b[^>]*formsubmit\.co[^>]*>', _add, text)


def swap_cdn(text, rel_prefix=""):
    # bootstrap css
    pat = r'<link[^>]*href="' + rel_prefix + r'vendor/bootstrap/css/bootstrap\.min\.css"[^>]*>'
    repl = ('<link rel="stylesheet" href="' + BS_CSS[0] + '" integrity="' + BS_CSS[1] +
            '" crossorigin="anonymous">')
    text, n1 = re.subn(pat, repl, text)
    # bootstrap bundle js
    pat2 = r'<script[^>]*src="' + rel_prefix + r'vendor/bootstrap/js/bootstrap\.bundle\.min\.js"[^>]*>\s*</script>'
    repl2 = ('<script src="' + BS_JS[0] + '" integrity="' + BS_JS[1] +
             '" crossorigin="anonymous"></script>')
    text, n2 = re.subn(pat2, repl2, text)
    stats["cdn_swaps"] += n1 + n2
    return text


def remove_accordions(text, rel_prefix=""):
    pat = (r'<script[^>]*src="' + rel_prefix +
           r'assets/js/accordions\.js"[^>]*>\s*</script>\s*')
    text, n = re.subn(pat, "", text)
    stats["accordion_removed"] += n
    return text


def _repair_json(raw):
    """Attempt to repair common JSON corruption; returns repaired string or None."""
    s = raw
    # wrong experimental context
    s = s.replace('"https://org.schema.org"', '"https://schema.org"')
    s = re.sub(r'"@context":\s*"https?://org\.schema\.org"', '"@context": "https://schema.org"', s)
    # stray corrupted fragments like: { sameAs": true, "@type": ...  or , sameAs": true,
    s = re.sub(r'[\{\[,]\s*sameAs"\s*:\s*(?:true|false)\s*,\s*', '{ ', s)
    s = re.sub(r',\s*sameAs"\s*:\s*(?:true|false)', '', s)
    # trailing commas
    s = re.sub(r',\s*([\}\]])', r'\1', s)
    try:
        json.loads(s)
        return s
    except ValueError:
        return None


def _rebuild_faq(raw):
    """Rebuild a FAQPage block from intact Question pairs found in corrupted JSON."""
    pairs = re.findall(
        r'\{\s*"@type"\s*:\s*"Question"\s*,\s*"name"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,\s*'
        r'"acceptedAnswer"\s*:\s*\{\s*"@type"\s*:\s*"Answer"\s*,\s*"text"\s*:\s*"((?:[^"\\]|\\.)*)"\s*\}\s*\}',
        raw)
    if len(pairs) < 2:
        return None
    faq = {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": n,
                           "acceptedAnswer": {"@type": "Answer", "text": t}} for n, t in pairs]}
    return json.dumps(faq, indent=2, ensure_ascii=False)


def enrich_jsonld(text):
    """Parse every JSON-LD block; repair corrupted ones; remove placeholder phone;
    enrich entities; re-dump valid JSON."""
    out = []
    pos = 0
    for m in re.finditer(r'<script\s+type="application/ld\+json"\s*>(.*?)</script>', text, re.S):
        out.append(text[pos:m.start()])
        raw = m.group(1)
        data = None
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            repaired = _repair_json(raw)
            if repaired is not None:
                raw = repaired
                try:
                    data = json.loads(raw)
                except (ValueError, TypeError):
                    data = None
            if data is None:
                rebuilt = _rebuild_faq(raw)
                if rebuilt is not None:
                    raw = rebuilt
                    try:
                        data = json.loads(raw)
                    except (ValueError, TypeError):
                        data = None
            if data is not None:
                stats["jsonld_repaired"] += 1
        if data is not None:
            _walk_fix(data)
            new_raw = json.dumps(data, indent=2, ensure_ascii=False)
            stats["jsonld_fixed"] += 1
        else:
            new_raw = raw  # unrepairable: leave as-is (validator will report)
        out.append('<script type="application/ld+json">\n' + new_raw + "\n</script>")
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def _walk_fix(node):
    if isinstance(node, list):
        for x in node:
            _walk_fix(x)
        return
    if not isinstance(node, dict):
        return
    # placeholder phone removal
    tel = node.get("telephone")
    if isinstance(tel, str) and "+1-000-000-0000" in tel:
        del node["telephone"]
        stats["phones_removed"] += 1
    # email lowercase
    for key in ("email",):
        v = node.get(key)
        if isinstance(v, str) and "@" in v:
            node[key] = v.lower()
    cp = node.get("contactPoint")
    if isinstance(cp, dict) and isinstance(cp.get("email"), str):
        cp["email"] = cp["email"].lower()
    t = node.get("@type")
    if t == "AccountingService" and str(node.get("@id", "")).endswith("#business"):
        node.setdefault("image", HERO_IMG)
        node.setdefault("logo", LOGO_IMG)
        node.setdefault("sameAs", [FB_URL, X_URL, LI_URL, CLUTCH_URL])
        node.setdefault("slogan", "Accurate books, clear financials, stress-free taxes for US small businesses.")
        node.setdefault("openingHoursSpecification", [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "opens": "09:00", "closes": "17:00"}])
        node.setdefault("hasOfferCatalog", {
            "@type": "OfferCatalog", "name": "Accounting & Bookkeeping Services",
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": name,
                 "url": DOMAIN + path}} for name, path in OFFERS]})
    if t == "Service":
        if "areaServed" not in node:
            node["areaServed"] = {"@type": "Country", "name": "United States"}
    if t in ("Article", "BlogPosting"):
        if "author" not in node:
            node["author"] = {"@type": "Organization", "name": "CountRights", "url": DOMAIN + "/"}
        if "publisher" not in node:
            node["publisher"] = {"@type": "Organization", "name": "CountRights",
                                 "logo": {"@type": "ImageObject", "url": LOGO_IMG}}
        if "image" not in node:
            node["image"] = HERO_IMG


ALT_MAP = {"quickbooks": "QuickBooks", "xero": "Xero", "sage": "Sage", "wave": "Wave",
           "freshbooks": "FreshBooks", "zoho-books": "Zoho Books", "netsuite": "NetSuite",
           "accountedge": "AccountEdge"}
LAZY_SKIP = ("slide_01", "slide_02", "slide_03", "logo.png", "small-business-bookkeeping-hero")


def fix_images(text):
    def _img(m):
        tag = m.group(0)
        low = tag.lower()
        src = re.search(r'src="([^"]+)"', tag)
        srcval = src.group(1).lower() if src else ""
        if "loading=" in low:
            return tag
        if any(s in srcval for s in LAZY_SKIP):
            return tag
        stats["lazy_added"] += 1
        extra = ' loading="lazy" decoding="async"'
        if "alt=" not in low:
            alt = ""
            for key, label in ALT_MAP.items():
                if key in srcval:
                    alt = label + " logo"
                    break
            extra += ' alt="' + alt + '"'
            stats["alt_added"] += 1
        return tag.replace("<img", "<img" + extra, 1)
    return re.sub(r"<img\b[^>]*>", _img, text)


def head_fallbacks(text, filename):
    if "</head>" not in text:
        return text
    inject = []
    if "fonts.gstatic.com" not in text:
        inject.append('<link rel="preconnect" href="https://fonts.googleapis.com">')
        inject.append('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>')
    if "og:image" not in text:
        inject.append('<meta property="og:image" content="' + HERO_IMG + '">')
        inject.append('<meta property="og:image:alt" content="CountRights - US Bookkeeping & Accounting Services">')
    if "twitter:card" not in text:
        inject.append('<meta name="twitter:card" content="summary_large_image">')
        m = re.search(r'<meta property="og:title" content="([^"]*)"', text)
        title = m.group(1) if m else "CountRights"
        m = re.search(r'<meta property="og:description" content="([^"]*)"', text)
        desc = m.group(1) if m else "Professional US bookkeeping, accounting support and software migration."
        inject.append('<meta name="twitter:title" content="' + title + '">')
        inject.append('<meta name="twitter:description" content="' + desc + '">')
        inject.append('<meta name="twitter:image" content="' + HERO_IMG + '">')
    if "google-site-verification" not in text:
        inject.append('<meta name="google-site-verification" content="' + SITE_VERIFICATION + '">')
    if inject:
        stats["head_fallbacks"] += 1
        block = "\n<!-- SEO/AEO fallbacks -->\n" + "\n".join(inject) + "\n"
        return text.replace("</head>", block + "</head>", 1)
    return text


def fix_canonical(text, relpath):
    if relpath == "index.html":
        self_url = DOMAIN + "/"
    elif relpath == "resources/index.html":
        self_url = DOMAIN + "/resources/"
    else:
        self_url = DOMAIN + "/" + relpath
    def _sub(m):
        if m.group(1) != self_url:
            stats["canonical_fixed"] += 1
            return '<link rel="canonical" href="' + self_url + '" />'
        return m.group(0)
    return re.sub(r'<link rel="canonical" href="([^"]+)"\s*/?>', _sub, text)


def fix_resource_links(text, relpath):
    """Inside /resources/ pages, links to root pages must use the ../ prefix."""
    if not relpath.startswith("resources/"):
        return text
    def _sub(m):
        name = m.group(1)
        if name in ROOT_PAGES:
            stats["root_links_fixed"] += 1
            return 'href="../' + name + '"'
        return m.group(0)
    return re.sub(r'href="([a-z0-9-]+\.html)"', _sub, text)


def is_article(relpath):
    return relpath.startswith("resources")


def transform_page(src_path, relpath):
    # A hand-rebuilt replacement exists for broken source pages -> use as-is
    override = os.path.join(OVERRIDES_DIR, relpath)
    if os.path.exists(override):
        os.makedirs(os.path.dirname(os.path.join(OUT, relpath)) or ".", exist_ok=True)
        shutil.copy2(override, os.path.join(OUT, relpath))
        stats["pages"] += 1
        stats["overrides"] += 1
        return
    text = read(src_path)
    prefix = "../" if is_article(relpath) else ""
    keep_accordions = relpath == "services.html"
    text = swap_cdn(text, prefix)
    if not keep_accordions:
        text = remove_accordions(text, prefix)
    text = fix_canonical(text, relpath)
    text = fix_resource_links(text, relpath)
    text = fix_dead_links(text)
    text = fix_emails(text)
    text = add_honeypots(text)
    text = enrich_jsonld(text)
    text = fix_images(text)
    text = head_fallbacks(text, relpath)
    write(os.path.join(OUT, relpath), text)
    stats["pages"] += 1


def regen_sitemap():
    urls = []
    for root, dirs, files in os.walk(OUT):
        for f in files:
            if f.endswith(".html"):
                rel = os.path.relpath(os.path.join(root, f), OUT).replace(os.sep, "/")
                if rel == "404.html":
                    continue
                urls.append(rel)
    urls.sort(key=lambda u: (u != "index.html", u != "services.html", u))
    today = date.today().isoformat()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel in urls:
        loc = DOMAIN + "/" if rel == "index.html" else DOMAIN + "/" + rel
        if rel == "index.html":
            pri, freq = "1.0", "weekly"
        elif rel in ("services.html", "pricing.html", "contact.html", "about.html"):
            pri, freq = "0.9", "weekly"
        elif rel.startswith("resources/"):
            pri, freq = "0.8", "monthly"
        elif rel in ("privacy-policy.html", "terms-of-service.html"):
            pri, freq = "0.3", "yearly"
        else:
            pri, freq = "0.9", "monthly"
        lines.append("  <url>")
        lines.append("    <loc>%s</loc>" % loc)
        lines.append("    <lastmod>%s</lastmod>" % today)
        lines.append("    <changefreq>%s</changefreq>" % freq)
        lines.append("    <priority>%s</priority>" % pri)
        lines.append("  </url>")
    lines.append("</urlset>")
    write(os.path.join(OUT, "sitemap.xml"), "\n".join(lines) + "\n")


def fix_fontawesome_file():
    src = os.path.join(SRC, "assets", "css", "fontawesome.css")
    if os.path.exists(src):
        write(os.path.join(OUT, "assets", "css", "fontawesome.css"), fix_fontawesome_css(read(src)))


def apply_overrides():
    """Any file under overrides/ replaces the transformed copy (for broken
    source files, patched scripts, etc.). Runs after transform."""
    count = 0
    for root, dirs, files in os.walk(OVERRIDES_DIR):
        for f in files:
            src = os.path.join(root, f)
            rel = os.path.relpath(src, OVERRIDES_DIR).replace(os.sep, "/")
            dst = os.path.join(OUT, rel)
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
            count += 1
    stats["overrides"] = count


def main():
    os.makedirs(OUT, exist_ok=True)
    copy_tree()
    # transform every html page
    for root, dirs, files in os.walk(SRC):
        for f in files:
            if not f.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(root, f), SRC).replace(os.sep, "/")
            if rel.startswith(".github"):
                continue
            transform_page(os.path.join(root, f), rel)
    fix_fontawesome_file()
    apply_overrides()
    regen_sitemap()
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
