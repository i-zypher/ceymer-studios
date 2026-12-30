#!/usr/bin/env python3
"""Builds the Ceymer Studios tech tip blog.

Source: blog-src/posts/*.md, each with a front matter block:

    ---
    title: Make the text on your phone bigger
    date: 2026-12-27
    category: tech        (tech = Today's Tech Tip, business = Big Tips for Small Business)
    type: iPhone & Android
    description: One sentence for Google results (under 160 characters).
    ---
    Body in simple Markdown: paragraphs, "## " headings, "1. " and "- " lists,
    **bold** and [links](https://ceymer-studios.com/local).

Output: public/blog/index.html, public/blog/<slug>/index.html, public/blog/feed.xml,
and the blog URLs in public/sitemap.xml. Run from the repo root:  python3 blog-src/build.py
Standard library only.
"""
import html
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "blog-src", "posts")
OUT = os.path.join(ROOT, "public", "blog")
SITEMAP = os.path.join(ROOT, "public", "sitemap.xml")
SITE = "https://ceymer-studios.com"

CATS = {
    "tech": ("Today's Tech Tip", "Phone help for iPhone and Android, from Pittsburgh's hands-on tech help team."),
    "business": ("Big Tips for Small Business", "Practical Google, website and tech tips for local business owners."),
}


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:70].rstrip("-")


def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        sys.exit(f"{path}: missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    for k in ("title", "date", "category", "description"):
        if not meta.get(k):
            sys.exit(f"{path}: missing {k}")
    if meta["category"] not in CATS:
        sys.exit(f"{path}: category must be tech or business")
    date.fromisoformat(meta["date"])
    meta["slug"] = meta.get("slug") or slugify(meta["title"])
    meta["body"] = m.group(2).strip()
    return meta


def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    def link(m):
        label, url = m.group(1), m.group(2)
        if not (url.startswith("/") or url.startswith(SITE) or url.startswith("tel:") or url.startswith("mailto:")):
            return label  # only our own links on this blog
        return f'<a href="{html.escape(url)}">{label}</a>'
    t = re.sub(r"\[(.+?)\]\((.+?)\)", link, t)
    return t


def render_md(body):
    out, para, lst, kind = [], [], [], None
    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
    def flush_list():
        nonlocal kind
        if lst:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in lst) + f"</{kind}>")
            lst.clear()
        kind = None
    for line in body.splitlines():
        s = line.strip()
        if not s:
            flush_para(); flush_list(); continue
        if s.startswith("## "):
            flush_para(); flush_list()
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif re.match(r"\d+\. ", s):
            flush_para()
            if kind != "ol": flush_list(); kind = "ol"
            lst.append(re.sub(r"^\d+\. ", "", s))
        elif s.startswith("- "):
            flush_para()
            if kind != "ul": flush_list(); kind = "ul"
            lst.append(s[2:])
        else:
            flush_list(); para.append(s)
    flush_para(); flush_list()
    return "\n".join(out)


def nice_date(d):
    d = date.fromisoformat(d)
    return d.strftime("%B ") + str(d.day) + d.strftime(", %Y")


HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{ogtype}">
<meta property="og:site_name" content="Ceymer Studios">
<meta property="og:title" content="{ogtitle}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://ceymer-studios.com/ceymer-logo.png">
<link rel="alternate" type="application/rss+xml" title="Ceymer Studios Tech Tips" href="/blog/feed.xml">
<link rel="icon" type="image/png" href="/local/ceymer-logo-gold.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/blog/blog.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<nav class="nav"><div class="wrap">
  <a class="brand" href="/"><img class="logo" src="/local/ceymer-logo-gold.png" alt="" width="36" height="36">Ceymer Studios</a>
  <ul><li><a href="/blog">Tech Tips</a></li><li><a href="/local">Services &amp; Prices</a></li><li><a href="/local#contact">Contact</a></li></ul>
  <a class="btn" href="tel:+18787871056">(878) 787-1056</a>
</div></nav>
"""

FOOT = """<footer><div class="wrap">
  <span>© {year} Ceymer Studios LLC · Jefferson Hills, PA · <a href="tel:+18787871056">(878) 787-1056</a> · <a href="mailto:contact@ceymer-studios.com">contact@ceymer-studios.com</a></span>
  <span>Steps can change with software updates. iPhone is a trademark of Apple Inc.; Android, Gmail and Google Business Profile are trademarks of Google LLC; Galaxy is a trademark of Samsung. Ceymer Studios is not affiliated with them.</span>
</div></footer>
</body>
</html>
"""

CTA = {
    "tech": """<aside class="cta"><h2>Want a hand with your phone?</h2><p>We’re a local Pittsburgh team. We come to you, help with phones, tablets, computers and Wi-Fi, and teach you how to do it yourself next time. Seniors 55 and older get 25% off the first hour.</p><p class="ctas"><a class="btn btn-primary" href="/local#pricing">See tech help prices</a> <a class="btn" href="tel:+18787871056">Call or text (878) 787-1056</a></p><p class="small">Have a tech question? Email it to <a href="mailto:contact@ceymer-studios.com">contact@ceymer-studios.com</a>. It could be the next Today’s Tech Tip.</p></aside>""",
    "business": """<aside class="cta"><h2>Run a business in Pittsburgh?</h2><p>We set up Google Business Profiles, tap-to-review cards and websites in person, at flat posted prices.</p><p class="ctas"><a class="btn btn-primary" href="/local">See services and prices</a> <a class="btn" href="/local#contact">Book a free 15-minute visit</a></p><p class="small">Have a question about running your business online? Email it to <a href="mailto:contact@ceymer-studios.com">contact@ceymer-studios.com</a>. It could be the next Big Tip.</p></aside>""",
}

PUBLISHER = {"@type": "Organization", "name": "Ceymer Studios", "url": SITE + "/", "logo": {"@type": "ImageObject", "url": SITE + "/ceymer-logo.png"}}


def post_page(p, newer, older, related):
    url = f"{SITE}/blog/{p['slug']}"
    cat_name = CATS[p["category"]][0]
    label = cat_name + (f" for {p['type']}" if p.get("type") else "")
    ld = {
        "@context": "https://schema.org", "@type": "BlogPosting",
        "headline": p["title"], "description": p["description"],
        "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
        "mainEntityOfPage": url, "url": url, "image": SITE + "/ceymer-logo.png",
        "author": PUBLISHER, "publisher": PUBLISHER, "articleSection": cat_name, "inLanguage": "en-US",
    }
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Tech Tips", "item": SITE + "/blog"},
        {"@type": "ListItem", "position": 2, "name": p["title"], "item": url}]}
    out = HEAD.format(title=html.escape(f"{p['title']} | Ceymer Studios Tech Tips"), desc=html.escape(p["description"]),
                      url=url, ogtype="article", ogtitle=html.escape(p["title"]),
                      ld=json.dumps([ld, crumbs]).replace("</", "<\\/"))
    out += '<main class="wrap post">\n'
    out += f'<p class="crumbs"><a href="/blog">Tech Tips</a> / {html.escape(cat_name)}</p>\n'
    out += f'<p class="kicker">{html.escape(label)}</p>\n<h1>{html.escape(p["title"])}</h1>\n'
    out += f'<p class="meta"><time datetime="{p["date"]}">{nice_date(p["date"])}</time> · Ceymer Studios, Pittsburgh</p>\n'
    out += f'<article class="body">\n{render_md(p["body"])}\n</article>\n'
    out += CTA[p["category"]] + "\n"
    if related:
        out += '<section class="related"><h2>More tips</h2><ul>' + "".join(
            f'<li><a href="/blog/{r["slug"]}">{html.escape(r["title"])}</a></li>' for r in related) + "</ul></section>\n"
    out += '<p class="pager">'
    if older: out += f'<a href="/blog/{older["slug"]}">← {html.escape(older["title"])}</a>'
    if newer: out += f'<a class="next" href="/blog/{newer["slug"]}">{html.escape(newer["title"])} →</a>'
    out += "</p>\n</main>\n"
    return out + FOOT.format(year=p["date"][:4])


def index_page(posts):
    url = SITE + "/blog"
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Ceymer Studios Tech Tips", "url": url,
          "description": "Daily phone and small business tech tips from Ceymer Studios in Pittsburgh.", "publisher": PUBLISHER,
          "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{SITE}/blog/{p['slug']}", "datePublished": p["date"]} for p in posts[:20]]}
    out = HEAD.format(title="Daily Tech Tips for iPhone, Android and Small Business | Ceymer Studios, Pittsburgh",
                      desc="Free daily tech tips from Ceymer Studios in Pittsburgh: step-by-step help for iPhone and Samsung Galaxy, scam safety, Gmail, and Google tips for local businesses.",
                      url=url, ogtype="website", ogtitle="Ceymer Studios Tech Tips", ld=json.dumps(ld).replace("</", "<\\/"))
    out += '<main class="wrap">\n<header class="blog-head"><p class="kicker">Free, every day</p><h1>Tech Tips from Pittsburgh</h1>'
    out += '<p class="lede">Short, step-by-step help for your phone and your business, from the Ceymer Studios team in Jefferson Hills. Real iPhone and Samsung Galaxy steps, plain words, no fluff.</p>'
    out += '<p class="filters"><a href="#tech">Today’s Tech Tip</a> <a href="#business">Big Tips for Small Business</a></p></header>\n'
    for key, (name, blurb) in CATS.items():
        items = [p for p in posts if p["category"] == key]
        if not items: continue
        out += f'<section class="cat" id="{key}"><h2>{html.escape(name)}</h2><p class="small">{html.escape(blurb)}</p><ul class="cards">'
        for p in items:
            out += (f'<li><a href="/blog/{p["slug"]}"><span class="date">{nice_date(p["date"])}'
                    + (f' · {html.escape(p["type"])}' if p.get("type") else "")
                    + f'</span><strong>{html.escape(p["title"])}</strong><span class="desc">{html.escape(p["description"])}</span></a></li>')
        out += "</ul></section>\n"
    out += "</main>\n"
    return out + FOOT.format(year=date.today().year)


def feed(posts):
    items = "".join(
        f"<item><title>{html.escape(p['title'])}</title><link>{SITE}/blog/{p['slug']}</link><guid>{SITE}/blog/{p['slug']}</guid>"
        f"<pubDate>{date.fromisoformat(p['date']).strftime('%a, %d %b %Y')} 12:00:00 -0500</pubDate><description>{html.escape(p['description'])}</description></item>"
        for p in posts[:30])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Ceymer Studios Tech Tips</title>'
            f"<link>{SITE}/blog</link><description>Daily phone and small business tech tips from Pittsburgh.</description>{items}</channel></rss>\n")


def update_sitemap(posts):
    sm = open(SITEMAP, encoding="utf-8").read()
    sm = re.sub(r"\s*<url><loc>https://ceymer-studios\.com/blog[^<]*</loc>.*?</url>", "", sm)
    newest = posts[0]["date"] if posts else date.today().isoformat()
    lines = [f'  <url><loc>{SITE}/blog</loc><lastmod>{newest}</lastmod><changefreq>daily</changefreq><priority>0.8</priority></url>']
    lines += [f'  <url><loc>{SITE}/blog/{p["slug"]}</loc><lastmod>{p.get("updated", p["date"])}</lastmod><priority>0.6</priority></url>' for p in posts]
    sm = sm.replace("</urlset>", "\n".join(lines) + "\n</urlset>")
    open(SITEMAP, "w", encoding="utf-8").write(sm)


def main():
    posts = [parse(os.path.join(SRC, f)) for f in sorted(os.listdir(SRC)) if f.endswith(".md")]
    seen = set()
    for p in posts:
        if p["slug"] in seen: sys.exit(f"duplicate slug {p['slug']}")
        seen.add(p["slug"])
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    os.makedirs(OUT, exist_ok=True)
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        related = [q for q in posts if q["category"] == p["category"] and q is not p][:4]
        d = os.path.join(OUT, p["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(post_page(p, newer, older, related))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(index_page(posts))
    open(os.path.join(OUT, "feed.xml"), "w", encoding="utf-8").write(feed(posts))
    update_sitemap(posts)
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    main()
