#!/usr/bin/env python3
"""
update_videos.py — keeps the Who Counts page (videos.html) showing the
two newest episodes.
=======================================================================
Run via CI:  .github/workflows/update-videos.yml (once a day, or by hand
             from the GitHub "Actions" tab)
Run locally: python update_videos.py

How it works:
  1. Reads the channel's public YouTube feed (no API key needed).
  2. Any new upload that isn't a Short is added to videos.json with the
     next episode number, its title (without "| Who Counts Ep N") and
     the first paragraph of its YouTube description.
  3. Rewrites the episode cards in videos.html between
     <!-- EPISODES-START --> and <!-- EPISODES-END --> with the two
     newest episodes, and the full list between
     <!-- ALL-EPISODES-START --> and <!-- ALL-EPISODES-END -->.

Only uses the Python standard library.
"""

import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCsWKaLsFpf4r7QC-IQlfiRw"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
DATA = Path("videos.json")
PAGE = Path("videos.html")
START = "<!-- EPISODES-START -->"
END = "<!-- EPISODES-END -->"
ALL_START = "<!-- ALL-EPISODES-START -->"
ALL_END = "<!-- ALL-EPISODES-END -->"
SHOW = 2  # how many episodes to show on the page

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def smart_quotes(s):
    s = re.sub(r"(\w)'(\w)", r"\1’\2", s)          # don't, it's
    s = re.sub(r"'(\d0s)", r"’\1", s)               # '90s
    s = re.sub(r"(^|[\s(\[—–-])'", r"\1‘", s)
    s = s.replace("'", "’")
    s = re.sub(r'(^|[\s(\[—–-])"', r"\1“", s)
    return s.replace('"', "”")


def clean_title(t):
    t = re.sub(r"\s*\|\s*Who Counts\b.*$", "", t, flags=re.I)
    return smart_quotes(t.strip())


def first_paragraph(desc):
    para = re.split(r"\n\s*\n", desc.strip(), maxsplit=1)[0]
    para = " ".join(para.split())
    if len(para) > 400:  # keep cards short: cut at a sentence end
        cut = para[:400].rsplit(". ", 1)[0]
        para = cut + "."
    return smart_quotes(para)


def fetch_feed():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    vids = []
    for e in root.findall("a:entry", NS):
        link = e.find("a:link", NS)
        href = link.get("href", "") if link is not None else ""
        if "/shorts/" in href:
            continue
        desc_el = e.find("media:group/media:description", NS)
        vids.append({
            "id": e.findtext("yt:videoId", namespaces=NS),
            "title": e.findtext("a:title", namespaces=NS) or "",
            "published": (e.findtext("a:published", namespaces=NS) or "")[:10],
            "description": desc_el.text if desc_el is not None and desc_el.text else "",
        })
    vids.sort(key=lambda v: v["published"])  # oldest first
    return vids


def month_label(date):
    y, m = date.split("-")[:2]
    return f"{MONTHS[int(m) - 1]} {y}"


def card(ep):
    t = html.escape(ep["title"], quote=False)
    ta = html.escape(ep["title"], quote=True)
    n = ep["number"]
    vid = ep["id"]
    return f"""      <!-- ===== EPISODE {n} ===== -->
      <article class="episode">
        <div class="video-frame">
          <iframe src="https://www.youtube-nocookie.com/embed/{vid}"
                  title="Who Counts, Episode {n}: {ta}"
                  loading="lazy"
                  allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                  referrerpolicy="strict-origin-when-cross-origin"
                  allowfullscreen></iframe>
        </div>
        <p class="kicker kicker--gold">Episode {n} · {month_label(ep["date"])}</p>
        <h3>{t}</h3>
        <p>{html.escape(ep["summary"], quote=False)}</p>
        <a href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener">Watch on YouTube<span class="visually-hidden"> (opens in a new tab)</span></a>
      </article>
"""


def row(ep):
    t = html.escape(ep["title"], quote=False)
    return (f'      <li><span class="row-title"><a href="https://www.youtube.com/watch?v={ep["id"]}" '
            f'target="_blank" rel="noopener">{t}<span class="visually-hidden"> (opens in a new tab)</span></a></span>'
            f'<span class="row-meta"><strong>Episode {ep["number"]} · {month_label(ep["date"])}</strong></span></li>\n')


def replace_between(page, start, end, inner):
    if start not in page or end not in page:
        sys.exit(f"Markers {start} / {end} not found in {PAGE}")
    block = start + "\n" + inner + "      " + end
    return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: block, page, flags=re.S)


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    eps = data["episodes"]
    known = {e["id"] for e in eps}

    try:
        feed = parse_feed(fetch_feed())
    except Exception as exc:  # network hiccup: keep the page as it is
        print(f"Could not read the YouTube feed ({exc}); rebuilding from videos.json only.")
        feed = []

    for v in feed:
        if v["id"] in known:
            continue
        num = max((e["number"] for e in eps), default=0) + 1
        eps.append({
            "number": num,
            "id": v["id"],
            "date": v["published"],
            "title": clean_title(v["title"]),
            "summary": first_paragraph(v["description"]),
        })
        known.add(v["id"])
        print(f"Added episode {num}: {v['title']}")

    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    page = PAGE.read_text(encoding="utf-8")
    by_newest = sorted(eps, key=lambda e: e["number"], reverse=True)
    newest = by_newest[:SHOW]
    page = replace_between(page, START, END, "\n".join(card(e) for e in newest))
    page = replace_between(page, ALL_START, ALL_END, "".join(row(e) for e in by_newest))
    PAGE.write_text(page, encoding="utf-8")
    print("Showing episodes:", ", ".join(str(e["number"]) for e in newest))


if __name__ == "__main__":
    main()
