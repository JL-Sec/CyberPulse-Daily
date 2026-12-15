"""Generate a static archive. Requires only Python 3.10+."""

import json
import math
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def safe(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty text")
    return escape(value.strip())


def source(item):
    link = item["url"]
    u = urlsplit(link)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.username is not None
        or re.search(r"[\s\\\x00-\x1f]", link)
    ):
        raise ValueError("Use absolute HTTPS source links without credentials")
    return f'<a rel="noreferrer" href="{safe(link)}">{safe(item["label"])} ↗</a>'


def load(path):
    raw = json.loads(path.read_text(encoding="utf8"))
    day = date.fromisoformat(raw["date"])
    stamp = day.isoformat()
    if path.stem != stamp or not 1 <= len(raw["stories"]) <= 6:
        raise ValueError(f"Check date and story count in {path}")
    articles = []
    headlines = []
    text = [raw["overview"]]
    for n, story in enumerate(raw["stories"], 1):
        title = safe(story["title"])
        headlines.append(safe(story.get("short_title", story["title"])))
        topic = safe(story["topic"])
        if not story["paragraphs"] or not story["sources"]:
            raise ValueError(f"Missing text or sources in {path}")
        text.extend([story["title"], story["topic"], *story["paragraphs"]])
        body = "".join(f"<p>{safe(p)}</p>" for p in story["paragraphs"])
        links = " ".join(source(s) for s in story["sources"])
        level = 1 if n == 1 else 2
        articles.append(
            f'<article id="story-{n}"><small>{n:02} &nbsp; / &nbsp; {topic}</small><h{level}>{title}</h{level}>{body}<div class="links">{links}</div></article>'
        )
    topics = list(dict.fromkeys(story["topic"] for story in raw["stories"]))
    title = safe(raw.get("archive_title", ", ".join(topics[:3])))
    minutes = math.ceil(len(" ".join(text).split()) / 210)
    count = len(articles)
    meta = f"{count} {'story' if count == 1 else 'stories'} &nbsp; · &nbsp; {minutes} min read"
    return dict(
        day=day,
        stamp=stamp,
        title=title,
        headlines=headlines,
        meta=meta,
        count=count,
        month=day.strftime("%B %Y"),
        label=day.strftime("%A %d %B %Y"),
        url=f"digests/{stamp[:4]}/{stamp[5:7]}/{stamp}.html",
        overview=safe(raw["overview"]),
        note=safe(raw["note"]),
        articles=articles,
        search=" ".join([title, *headlines, safe(" ".join(text))]),
    )


def page(title, body, home):
    style = (ROOT / "style.css").read_text(encoding="utf8")
    script = (ROOT / "controls.js").read_text(encoding="utf8")
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>{title} · CyberPulse</title><style>{style}</style></head>
<body><header><div><div class="masthead"><a class="brand" href="{home}"><svg viewBox="0 0 36 28" width="36" height="28" aria-hidden="true"><path d="M1 15h8l5-12 7 22 5-14 3 4h6" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/></svg>Cyber<span>Pulse</span></a><small>Daily Cyber Intelligence</small></div>
<button hidden id="theme">Light mode</button></div></header>
<main>{body}</main><footer>CyberPulse &nbsp; / &nbsp; Independent cybersecurity digest · UK time</footer>
<script>{script}</script></body></html>"""


def archive(days):
    latest = days[0]
    links = "".join(
        f'<li><a href="{latest["url"]}#story-{number}">{headline}</a></li>'
        for number, headline in enumerate(latest["headlines"], 1)
    )
    body = f"""<h1 class="edition-date"><time datetime="{latest["stamp"]}">{latest["day"]:%A, %d %B %Y}</time></h1>
<section class="hero" aria-labelledby="edition-heading">
<div class="edition-top"><h2 id="edition-heading">Latest briefing</h2><span>{latest["meta"]}</span></div>
<ol>{links}</ol>
<div class="cta"><a href="{latest["url"]}">Read briefing &nbsp; →</a></div></section>
<div class="bar"><h2>Intelligence archive</h2><input hidden id="search" type="search" aria-label="Search all editions" placeholder="Search headlines, topics or dates…"></div>
<p id="status" role="status">{len(days)} editions · {sum(d["count"] for d in days)} stories</p>"""
    month = None
    for d in days:
        if month != d["month"]:
            if month:
                body += "</section>"
            month = d["month"]
            body += f'<section class="month"><h3>{month}</h3>'
        body += f"""<a class="row" href="{d["url"]}" data-text="{d["stamp"]} {d["label"]} {d["search"]}">
<time datetime="{d["stamp"]}">{d["day"]:%d %b}</time><div>{d["title"]}<sub>{d["meta"]}</sub></div><span>↗</span></a>"""
    return page("Daily Cyber Intelligence", body + "</section>", "index.html")


def build():
    days = [load(p) for p in sorted((ROOT / "editions").glob("*.json"), reverse=True)]
    output = {}
    for i, d in enumerate(days):
        home = "../../../index.html"
        body = f"""<nav><a href="{home}">← All editions</a><span>{d["meta"]}</span></nav>
<time datetime="{d["stamp"]}">{d["label"]}</time>
{d["articles"][0]}<aside><small>60-second briefing</small><p>{d["overview"]}</p></aside>
{"".join(d["articles"][1:])}<p class="note">{d["note"]}</p><nav>"""
        for pos, label in ((i + 1, "← Older"), (i - 1, "Newer →")):
            if 0 <= pos < len(days):
                body += f'<a href="../../../{days[pos]["url"]}">{label} · {days[pos]["day"]:%d %b}</a>'
        output[d["url"]] = page(d["label"], body + "</nav>", home)
    output["index.html"] = archive(days)
    for path, data in output.items():
        dest = ROOT / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(data, encoding="utf8")


if __name__ == "__main__":
    build()
