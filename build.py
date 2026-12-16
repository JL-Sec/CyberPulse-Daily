"""Generate a static archive. Requires only Python 3.10+."""

import hashlib
import json
import math
import re
from datetime import date, datetime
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


SITE = "https://jl-sec.github.io/CyberPulse-Daily/"


def share(path, title):
    return f"""<a class="share" href="{SITE}{safe(path)}" data-title="{title}" aria-label="Share {title}">
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3m-5 5 5-5 5 5M5 12H3v9h18v-9h-2"/></svg>Share</a>"""


def preview(path, title, description):
    url = SITE + safe(path)
    return f"""<link rel="canonical" href="{url}">
<meta property="og:site_name" content="CyberPulse">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="{SITE}icons/pulse-512.png">
<meta property="og:image:alt" content="CyberPulse">
<meta name="twitter:card" content="summary">"""


def load(path, cases):
    raw = json.loads(path.read_text(encoding="utf8"))
    day = date.fromisoformat(raw["date"])
    stamp = day.isoformat()
    if path.stem != stamp or not 1 <= len(raw["stories"]) <= 5:
        raise ValueError(f"Check date and story count in {path}")
    articles = []
    stories = []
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
        if tag.casefold() == "breach" and not story.get("incident"):
            raise ValueError(f"Breach story {n} in {path} needs an incident report")
        badges.append(badge(tag))
        text.append(tag)
        if "incident" in story:
            slug = story["incident"]
            case = cases[slug]
            links += f' <a href="../../../breaches/{slug}.html">Incident report · {safe(case["name"])}</a>'
            case["related"].append(
                f'<a href="../digests/{stamp[:4]}/{stamp[5:7]}/{stamp}.html#story-{n}">{stamp} · {title}</a>'
            )
        story_path = f"digests/{stamp[:4]}/{stamp[5:7]}/{stamp}-story-{n}.html"
        button = share(story_path, title)
        stories.append(
            dict(
                path=story_path,
                title=title,
                topic=topic,
                body=body,
                description=safe(story["paragraphs"][0]),
                links=links,
            )
        )
        articles.append(
            f'<article id="story-{n}"><details class="story">'
            f"<summary><h2><small>{n:02} &nbsp; / &nbsp; {topic}</small>{title}</h2>"
            f'<span class="toggle" aria-hidden="true"></span></summary>'
            f'{body}<div class="links">{links}{button}</div></details></article>'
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
        stories=stories,
        search=" ".join([title, *headlines, safe(" ".join(text))]),
    )


def page(title, body, home, tracker=False, briefing=False, metadata=""):
    root = home.removesuffix("index.html")
    tabs = [
        (home, "Daily briefing"),
        (root + "breaches/index.html", "Breach Intelligence"),
        (home + "#archive", "Archive"),
    ]
    icons = [
        "M3 10L12 3L21 10V21H15V14H9V21H3Z",
        "M12 3L20 6V12Q20 18 12 22Q4 18 4 12V6Z M9 12L11 14L15 10",
        "M3 4H21V9H3Z M5 9V20H19V9 M10 13H14",
    ]
    active = ' aria-current="page"'
    menu = "".join(
        f'<a href="{href}"{active if idx == int(tracker) else ""}>'
        f'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="{icons[idx]}"/></svg>{label}</a>'
        for idx, (href, label) in enumerate(tabs)
    )
    style = (ROOT / "style.css").read_text(encoding="utf8")
    script = (ROOT / "controls.js").read_text(encoding="utf8")
    if tracker and '<figure class="locator"' in body:
        style += GLOBE_CSS
        script += GLOBE_JS
    if briefing:
        style += (ROOT / "briefing.css").read_text(encoding="utf8")
        script += (ROOT / "briefing.js").read_text(encoding="utf8")
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="manifest" href="{root}manifest.webmanifest">
<link rel="apple-touch-icon" sizes="180x180" href="{root}icons/pulse-180.png">
<link rel="icon" type="image/png" href="{root}icons/pulse-192.png">
<meta name="theme-color" content="#090f1c">
<meta name="apple-mobile-web-app-title" content="CyberPulse">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
{metadata}
<meta name="referrer" content="no-referrer"><title>{title} · CyberPulse</title><style>{style}</style></head>
<body><header><div><div class="masthead"><a class="brand" href="{home}"><svg viewBox="0 0 36 28" width="36" height="28" aria-hidden="true"><path d="M1 15h8l5-12 7 22 5-14 3 4h6" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/></svg>Cyber<span>Pulse</span></a><small>Daily Cyber Intelligence</small></div>
<button hidden id="theme">Light mode</button></div><nav class="tabs" aria-label="Main">{menu}</nav></header>
<main><div id="offline" hidden role="status">Offline · Showing a saved copy</div>{body}</main><footer>CyberPulse &nbsp; / &nbsp; Independent cybersecurity digest · UK time</footer>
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


def activity(case):
    """Only publication and material changes affect ordering."""
    added = case["added_at"]
    latest = case.get("updated_at", added)
    for stamp in (added, latest):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", stamp):
            raise ValueError("Expected a UTC publication timestamp ending in Z")
        datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    if "updated_at" in case and latest <= added:
        raise ValueError("Update must follow publication")
    return latest


def read_cases():
    cases = {}
    for p in sorted((ROOT / "incidents").glob("*.json")):
        item = json.loads(p.read_text(encoding="utf8"))
        activity(item)
        dates = [date.fromisoformat(e["date"]) for e in item["timeline"]]
        if item.get("disclosed_on"):
            disclosed = date.fromisoformat(item["disclosed_on"])
            if disclosed.isoformat() != item["disclosed_on"] or disclosed > dates[-1]:
                raise ValueError(f"Check disclosure date in {p}")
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
        item["path"] = f"breaches/{p.stem}.html"
        item["related"] = []
        cases[p.stem] = item
    return cases


def pretty(stamp):
    return date.fromisoformat(stamp).strftime("%d %b %Y").lstrip("0")


# Natural Earth 1:110m, equirectangular at two units per degree.
WORLD = json.loads((ROOT / "world.json").read_text(encoding="utf8"))


GLOBE_JS = (ROOT / "globe.js").read_text(encoding="utf8")
GLOBE_CSS = (ROOT / "globe.css").read_text(encoding="utf8")
LINES = json.loads((ROOT / "globe.json").read_text(encoding="utf8"))
WORLD_HASH = hashlib.sha256(
    (json.dumps([WORLD, LINES]) + GLOBE_JS + GLOBE_CSS).encode()
).hexdigest()


def country_map(country):
    point = WORLD["points"].get(country)
    if not point:
        return ""
    x, y = point
    return f"""<figure class="locator" data-x="{x}" data-y="{y}">
<canvas hidden width="400" height="400" tabindex="0" role="img"
 aria-label="Globe centred on {safe(country)}. Drag or use arrow keys to rotate. Tap or press Home to re-centre."
 data-borders="{safe(LINES["borders"])}" data-polar="{safe(LINES["polar"])}"></canvas>
<svg viewBox="0 0 720 300" aria-hidden="true">
<path fill="currentColor" fill-rule="evenodd" d="{WORLD["land"]}"/>
<g transform="translate({x} {y})" fill="var(--mint)">
<circle r="30" opacity=".18"/><circle r="21" fill="none" stroke="var(--mint)" stroke-width="2"/>
<circle r="10" stroke="var(--bg)" stroke-width="4"/></g></svg>
<figcaption>Report country <strong>{safe(country)}</strong></figcaption></figure>"""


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
<section class="casehead"><div class="case-intro"><div class="report-heading"><small>{country} &nbsp; / &nbsp; {sector}</small>
{share(c["path"], name + " · Breach Intelligence")}</div><h1>{name}</h1>
{country_map(c["country"])}<p>{safe(c["impact"])}</p></div>
<dl><div><dt>Last known status</dt><dd>{status} · {pretty(c["timeline"][-1]["date"])}</dd></div>
<div><dt>Access or exposure</dt><dd>{access}</dd></div>
<div><dt>Attribution</dt><dd>{actor}</dd></div></dl></section>
<h2>How it happened</h2><p>{safe(c["how"])}</p>{mapping}
<div class="chronology"><h2>Incident timeline</h2><button hidden id="reverse">Newest first</button></div><ol class="history">{timeline}</ol>
<aside><small>Defensive priority</small><p>{safe(c["priority"])}</p></aside>
<h2>Evidence</h2><p>{confidence} · Sources reviewed {pretty(c["reviewed"])}</p>
<p class="note">First known disclosure · {pretty(c["disclosed_on"]) if c.get("disclosed_on") else "Unknown"}</p>
<p class="note">Confidence concerns the incident itself. Attribution and scope may change. Dates include disclosures and follow-up reporting.</p>
<div class="links">{evidence}</div>{related}""",
        "../index.html",
        True,
        metadata=preview(
            c["path"],
            name + " · Breach Intelligence",
            "Updated " + pretty(c["timeline"][-1]["date"]) + " · " + safe(c["impact"]),
        ),
    )


def tracker_pages(cases, needs_render=None):
    pages = {}
    rows = []
    for slug, c in sorted(
        cases.items(), key=lambda pair: (activity(pair[1]), pair[1]["timeline"][-1]["date"]), reverse=True
    ):
        path = f"breaches/{slug}.html"
        if needs_render is None or needs_render(path, [c, WORLD_HASH]):
            pages[path] = case_page(c)
        stamp = c["timeline"][-1]["date"]
        published = activity(c)
        kind = "Updated" if "updated_at" in c else "Added"
        disclosed = c.get("disclosed_on", "")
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
        rows.append(f"""<a class="incident" href="{slug}.html" data-country="{country}" data-sector="{sector}" data-state="{status}" data-actor="{actor}" data-name="{name}" data-activity="{published}" data-kind="{kind}" data-disclosed="{disclosed}">
<strong>{name} <span class="fresh" hidden></span><sub>{country} · {sector}</sub></strong><span class="route">{access}</span><span class="badge {tone}">{status}</span><div class="when"><time datetime="{published}">{kind} {pretty(published[:10])}</time><sub>Evidence {pretty(stamp)}</sub></div></a>""")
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
<h1>Breach Intelligence</h1><p class="note">New reports and significant developments appear first. NEW and UPDATED badges last 24 hours. Routine checks don’t change the order.</p>
<div id="filters" hidden><input type="search" aria-label="Search incidents" placeholder="Organisation, actor or access…">{filters}<button type="button">Reset</button></div>
<div class="sortbar"><p id="total" role="status">{len(rows)} incidents</p>
<label hidden id="order-label">Sort by <select id="order">
<option value="latest">Latest activity</option><option value="disclosure">Latest disclosed</option>
<option value="oldest">Oldest first</option><option value="name">Organisation A–Z</option>
<option value="active">Active investigations first</option></select></label></div>
<div class="incident columns" aria-hidden="true"><span>Organisation</span><span>Access or exposure</span><span>Last known status</span><span id="date-label">CyberPulse activity</span></div>
<div id="reports">{"".join(rows)}</div>
<details><summary>How we assess evidence</summary><p>Confirmed means we checked a primary statement. Reported relies on published journalism. Alleged means a claim is unverified. Unknown means the evidence is insufficient. Supplier exposure identifies where data was held, without assuming how the supplier was compromised.</p></details>""",
        "../index.html",
        True,
    )
    return pages


def digest(data):
    return hashlib.sha256(data).hexdigest()


def story_page(day, story, number):
    title = story["title"]
    stamp = day["stamp"]
    link = f"{stamp}.html#story-{number}"
    body = f"""<nav><a href="{link}">← Full briefing</a>{share(story["path"], title)}</nav>
<article><small>{story["topic"]} · <time datetime="{stamp}">{day["label"]}</time></small>
<h1>{title}</h1>{story["body"]}<div class="links">{story["links"]}</div></article>
<p class="note">{day["note"]}</p>"""
    return page(
        title,
        body,
        "../../../index.html",
        metadata=preview(
            story["path"], title, pretty(stamp) + " · " + story["description"]
        ),
    )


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
    assets = [
        digest((ROOT / name).read_bytes()) for name in ("briefing.css", "briefing.js")
    ]
    for i, d in enumerate(days):
        for number, story in enumerate(d["stories"], 1):
            if needs_render(story["path"], [story, d["label"], d["note"]]):
                output[story["path"]] = story_page(d, story, number)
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
