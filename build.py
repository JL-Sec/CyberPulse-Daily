"""Generate a static archive. Requires only Python 3.10+."""

import hashlib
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


def badge(label):
    colour = {
        "Identity": "violet",
        "Active Directory": "violet",
        "Breach": "rose",
        "Ransomware": "rose",
        "Tool update": "blue",
        "Windows": "blue",
        "App security": "blue",
        "Industrial": "gold",
        "UK security": "gold",
    }.get(label, "mint")
    return f'<span class="badge {colour}">{safe(label)}</span>'


def load(path, cases):
    raw = json.loads(path.read_text(encoding="utf8"))
    day = date.fromisoformat(raw["date"])
    stamp = day.isoformat()
    if path.stem != stamp or not 1 <= len(raw["stories"]) <= 5:
        raise ValueError(f"Check date and story count in {path}")
    articles = []
    headlines = []
    badges = []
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
        tag = story.get("tag", story["topic"])
        badges.append(badge(tag))
        text.append(tag)
        if "incident" in story:
            slug = story["incident"]
            case = cases[slug]
            links += f' <a href="../../../breaches/{slug}.html">Incident report · {safe(case["name"])}</a>'
            case["related"].append(
                f'<a href="../digests/{stamp[:4]}/{stamp[5:7]}/{stamp}.html#story-{n}">{stamp} · {title}</a>'
            )
        articles.append(
            f'<article id="story-{n}"><details class="story">'
            f'<summary><h2><small>{n:02} &nbsp; / &nbsp; {topic}</small>{title}</h2>'
            f'<span class="toggle" aria-hidden="true"></span></summary>'
            f'{body}<div class="links">{links}</div></details></article>'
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
        badges=badges,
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


def page(title, body, home, tracker=False, briefing=False):
    root = home.removesuffix("index.html")
    tabs = [
        (home, "Daily briefing"),
        (root + "breaches/index.html", "Breach Intelligence"),
        (home + "#archive", "Archive"),
    ]
    active = ' aria-current="page"'
    menu = "".join(
        f'<a href="{href}"{active if idx == int(tracker) else ""}>{label}</a>'
        for idx, (href, label) in enumerate(tabs)
    )
    style = (ROOT / "style.css").read_text(encoding="utf8")
    script = (ROOT / "controls.js").read_text(encoding="utf8")
    if briefing:
        style += (ROOT / "briefing.css").read_text(encoding="utf8")
        script += (ROOT / "briefing.js").read_text(encoding="utf8")
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>{title} · CyberPulse</title><style>{style}</style></head>
<body><header><div><div class="masthead"><a class="brand" href="{home}"><svg viewBox="0 0 36 28" width="36" height="28" aria-hidden="true"><path d="M1 15h8l5-12 7 22 5-14 3 4h6" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/></svg>Cyber<span>Pulse</span></a><small>Daily Cyber Intelligence</small></div>
<button hidden id="theme">Light mode</button></div><nav class="tabs" aria-label="Main">{menu}</nav></header>
<main>{body}</main><footer>CyberPulse &nbsp; / &nbsp; Independent cybersecurity digest · UK time</footer>
<script>{script}</script></body></html>"""


def archive(days):
    latest = days[0]
    links = "".join(
        f'<li><a href="{latest["url"]}#story-{number}"><span>{headline}</span>{latest["badges"][number - 1]}</a></li>'
        for number, headline in enumerate(latest["headlines"], 1)
    )
    body = f"""<h1 class="edition-date"><time datetime="{latest["stamp"]}">{latest["day"]:%A, %d %B %Y}</time></h1>
<section class="hero" aria-labelledby="edition-heading">
<div class="edition-top"><h2 id="edition-heading">Latest briefing</h2><span>{latest["meta"]}</span></div>
<ol>{links}</ol>
<div class="cta"><a href="{latest["url"]}">Read briefing &nbsp; →</a></div></section>
<div class="bar" id="archive"><h2>Intelligence archive</h2><input hidden id="search" type="search" aria-label="Search all editions" placeholder="Search headlines, topics or dates…"></div>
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


def read_cases():
    cases = {}
    for p in sorted((ROOT / "incidents").glob("*.json")):
        item = json.loads(p.read_text(encoding="utf8"))
        dates = [date.fromisoformat(e["date"]) for e in item["timeline"]]
        if (
            not re.fullmatch("[a-z0-9-]+", p.stem)
            or p.stem == "index"
            or not item["sources"]
            or not dates
            or dates != sorted(dates)
            or dates[-1] > date.fromisoformat(item["reviewed"])
            or item["confidence"] not in ("Confirmed", "Reported", "Alleged", "Unknown")
        ):
            raise ValueError(f"Check incident {p}")
        item["related"] = []
        cases[p.stem] = item
    return cases


def pretty(stamp):
    return date.fromisoformat(stamp).strftime("%d %b %Y").lstrip("0")


def case_page(c):
    name, country, sector, access, status, actor, confidence = [
        safe(c[k])
        for k in (
            "name",
            "country",
            "sector",
            "access",
            "status",
            "actor",
            "confidence",
        )
    ]
    timeline = "".join(
        f'<li><time datetime="{e["date"]}">{pretty(e["date"])}</time><p>{safe(e["event"])}</p></li>'
        for e in c["timeline"]
    )
    evidence = " ".join(source(s) for s in c["sources"])
    related = (
        '<h2>In the briefing</h2><div class="links">'
        + " ".join(c["related"])
        + "</div>"
        if c["related"]
        else ""
    )
    mapping = ""
    if "attack" in c:
        code = c["attack"]
        if not re.fullmatch("T[0-9]{4}", code):
            raise ValueError("Invalid technique")
        mapping = f'<p>Analyst mapping · <a href="https://attack.mitre.org/techniques/{code}/">MITRE ATT&amp;CK {code}</a></p>'
    return page(
        name,
        f"""<a href="index.html">← All incidents</a>
<section class="casehead"><small>{country} &nbsp; / &nbsp; {sector}</small>
<h1>{name}</h1><p>{safe(c["impact"])}</p>
<dl><div><dt>Last known status</dt><dd>{status} · {pretty(c["timeline"][-1]["date"])}</dd></div>
<div><dt>Access or exposure</dt><dd>{access}</dd></div>
<div><dt>Attribution</dt><dd>{actor}</dd></div></dl></section>
<h2>How it happened</h2><p>{safe(c["how"])}</p>{mapping}
<div class="chronology"><h2>Incident timeline</h2><button hidden id="reverse">Newest first</button></div><ol class="history">{timeline}</ol>
<aside><small>Defensive priority</small><p>{safe(c["priority"])}</p></aside>
<h2>Evidence</h2><p>{confidence} · Sources reviewed {pretty(c["reviewed"])}</p>
<p class="note">Confidence concerns the incident itself. Attribution and scope may change. Dates include disclosures and follow-up reporting.</p>
<div class="links">{evidence}</div>{related}""",
        "../index.html",
        True,
    )


def tracker_pages(cases, needs_render=None):
    pages = {}
    rows = []
    for slug, c in sorted(
        cases.items(), key=lambda pair: pair[1]["timeline"][-1]["date"], reverse=True
    ):
        path = f"breaches/{slug}.html"
        if needs_render is None or needs_render(path, c):
            pages[path] = case_page(c)
        stamp = c["timeline"][-1]["date"]
        name, country, sector, access, status, actor = [
            safe(c[k])
            for k in ("name", "country", "sector", "access", "status", "actor")
        ]
        tone = (
            "gold"
            if status in ("Investigating", "Notifying")
            else "mint"
            if status in ("Restored", "Contained", "Remediated")
            else "blue"
        )
        rows.append(f"""<a class="incident" href="{slug}.html" data-country="{country}" data-sector="{sector}" data-state="{status}" data-actor="{actor}" data-update="{stamp}">
<strong>{name}<sub>{country} · {sector}</sub></strong><span class="route">{access}</span><span class="badge {tone}">{status}</span><div class="when"><time datetime="{stamp}">{pretty(stamp)}</time></div></a>""")
    filters = ""
    for field, key, label in [
        ("country", "country", "countries"),
        ("sector", "sector", "sectors"),
        ("state", "status", "statuses"),
    ]:
        options = "".join(
            f"<option>{safe(value)}</option>"
            for value in sorted({c[key] for c in cases.values()})
        )
        filters += f'<select aria-label="Filter by {key}" data-key="{field}"><option value="">All {label}</option>{options}</select>'
    pages["breaches/index.html"] = page(
        "Breach Intelligence",
        f"""<small>Incident tracker</small>
<h1>Breach Intelligence</h1><p class="note">Follow disclosures, investigations and recovery. Status reflects the last cited update, which may be earlier than the latest review.</p>
<div id="filters" hidden><input type="search" aria-label="Search incidents" placeholder="Organisation, actor or access…">{filters}<button type="button">Reset</button></div>
<p id="total" role="status">{len(rows)} incidents</p>
<div class="incident columns" aria-hidden="true"><span>Organisation</span><span>Access or exposure</span><span>Last known status</span><span>Last update</span></div>
{"".join(rows)}
<details><summary>How we assess evidence</summary><p>Confirmed means we checked a primary statement. Reported relies on published journalism. Alleged means a claim is unverified. Unknown means the evidence is insufficient. Supplier exposure identifies where data was held, without assuming how the supplier was compromised.</p></details>""",
        "../index.html",
        True,
    )
    return pages


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build():
    # Persist input and output fingerprints so even a fresh clone can skip reports.
    manifest = ROOT / ".report-hashes.json"
    old = json.loads(manifest.read_text(encoding="utf8")) if manifest.exists() else {}
    shared = [
        digest((ROOT / name).read_bytes())
        for name in ("build.py", "style.css", "controls.js")
    ]
    state = {}

    def needs_render(path, inputs):
        key = digest(json.dumps([shared, inputs], sort_keys=True, default=str).encode())
        dest = ROOT / path
        if (
            path in old
            and old[path]["input"] == key
            and dest.is_file()
            and digest(dest.read_bytes()) == old[path]["output"]
        ):
            state[path] = old[path]
            return False
        state[path] = {"input": key}
        return True

    cases = read_cases()
    days = [
        load(p, cases) for p in sorted((ROOT / "editions").glob("*.json"), reverse=True)
    ]
    output = tracker_pages(cases, needs_render)
    assets = [digest((ROOT / name).read_bytes()) for name in ("briefing.css", "briefing.js")]
    for i, d in enumerate(days):
        neighbours = [
            (days[j]["url"], days[j]["stamp"])
            for j in (i - 1, i + 1)
            if 0 <= j < len(days)
        ]
        if not needs_render(d["url"], [d, neighbours, assets]):
            continue
        home = "../../../index.html"
        body = f"""<nav><a href="{home}">← All editions</a><span>{d["meta"]}</span></nav>
<h1 class="brief-date"><time datetime="{d["stamp"]}">{d["label"]}</time></h1>
<aside><small>60-second briefing</small><p>{d["overview"]}</p></aside>
{"".join(d["articles"])}<p class="note">{d["note"]}</p><nav>"""
        for pos, label in ((i + 1, "← Older"), (i - 1, "Newer →")):
            if 0 <= pos < len(days):
                body += f'<a href="../../../{days[pos]["url"]}">{label} · {days[pos]["day"]:%d %b}</a>'
        output[d["url"]] = page(d["label"], body + "</nav>", home, briefing=True)
    output["index.html"] = archive(days)
    for path, data in output.items():
        if path in state:
            state[path]["output"] = digest(data.encode())
    output[manifest.name] = json.dumps(state, sort_keys=True, indent=2) + "\n"
    for path, data in output.items():
        dest = ROOT / path
        if dest.is_file() and dest.read_bytes() == data.encode():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data.encode())


if __name__ == "__main__":
    build()
