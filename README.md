# CyberPulse Daily

[Open the archive](https://jl-sec.github.io/CyberPulse-Daily/)

Independent UK cybersecurity briefings. Dates refer to editions. Each article links to
the available evidence. Check current vendor guidance before acting.

## Publish an edition

1. Add a UTF-8 file named editions/YYYY-MM-DD.json using the existing entries as examples.
   Use a matching ISO date, an overview, a coverage note and one to five stories including the lead.
   Write the 60-second overview as a short news roundup in two to four sentences.
   Lead with the most significant development, who was affected and the impact.
   Distinguish reported claims from confirmed events and disclosure dates from
   incident dates. Keep vulnerability and support stories to a short news paragraph.
   Cover affected products, impact and credible evidence of exploitation.
   Omit routine checks, remediation instructions and administrator task lists.
   Link to the advisory for technical guidance.
   Describe actual source gaps separately in the edition’s coverage note.
   Each story needs a topic, title, paragraphs and sources with label and HTTPS URL.
   Use plain text. Only include material suitable for public distribution.
2. Run `python3 build.py` from a clean checkout with Python 3.10 or newer.
   Review the homepage, new digest and navigation changes to the adjacent edition.
3. Commit the new JSON, changed .report-hashes.json and changed HTML together. GitHub Pages serves
   the repository root from main. No external dependencies, analytics or tracking.

The daily research task runs outside GitHub. An unavailable source or missed run
does not remove prior editions. To correct an edition, edit its JSON and rebuild.
Search and theme switching use optional inline JavaScript. All editions are
readable offline with JavaScript disabled.

For the archive, include an `archive_title` on the edition (two or three key
subjects such as "Kerberos, Node.js & WordPress") and a compact `short_title`
on each story. The homepage uses these for the archive row and clickable
contents. Keep the full `title` for the report. Older entries without these
fields fall back to topics and full headlines. The latest edition is labelled
“Today’s briefing” only when its date matches the current London date.

## Breach Intelligence

Each file in `incidents/` represents one incident. Use a permanent lower-case
slug with letters, numbers and hyphens. Follow the existing JSON examples.
Keep a chronological timeline of dated events and a dated HTTPS source list.
Use the actual disclosure date when the compromise date is unknown and call
out approximate dates in prose. The final event supplies the evidence date. Set `reviewed` to the UK date the evidence was checked. Do not
advance a timeline just because another day has passed.

Use Confirmed for a checked primary statement, Reported for journalism,
Alleged for unverified claims and Unknown for insufficient evidence. Qualify
attribution separately. Use Unknown for undisclosed facts. Optional `attack`
is an analyst mapping to a supported MITRE ATT&CK technique such as T1078.
Keep lessons defensive. Never publish personal records or leaked material.

Track specific incidents affecting named organisations. Keep broad campaigns
in the briefing. Link stories to the matching report slug via `incident`.
The build requires this link on every story tagged `Breach`.

- Set `added_at` once when preparing a new report for publication. Use UTC
  seconds from `date -u +%Y-%m-%dT%H:%M:%SZ`. Preserve this timestamp.
- Set or advance `updated_at` in the same format only when publishing a
  significant verified development. Routine checks, copy edits and links
  from new briefings leave both timestamps unchanged.
- Set `disclosed_on` to the first supported public disclosure or notification
  date (YYYY-MM-DD). Omit it if unknown.

Latest activity sorts by publication or material update, newest first.
Today and Yesterday use London calendar dates. NEW and UPDATED last 24 hours
across midnight. Oldest first reverses activity dates. Latest disclosed
puts unknown dates last. Other options sort by organisation or show
investigations first. Without JavaScript the latest activity order remains.


Use a short `tag` such as Identity, Active Directory, App security, Web security,
Breach, Ransomware, Industrial, UK security, Windows or Tool update. Without a
tag the homepage uses the topic. Colours describe subjects, not severity.

Run `python3 build.py` and `python3 -m unittest`. Review generated changes
including breaches/index.html, individual breach reports and any digest
links. Commit the changed data and generated pages together. The daily task
checks public updates separately from this offline build.

## Daily review and incremental builds

Run `python3 reviews.py YYYY-MM-DD` with the UK date for the routine review list.
Active cases are due daily and Contained cases on Mondays. Restored, Remediated,
Impact assessed, Resolved, Historical and Closed cases have no scheduled review.
Investigate credible new evidence from normal news monitoring immediately for
any case. Keep ongoing investigations active even when service has returned.
Do not infer closure from age or lack of coverage.

The offline build uses `.report-hashes.json` to skip rendering unchanged
reports across checkouts. It tracks shared code and assets, report inputs,
cross-links, adjacent editions and output checksums. Commit the updated
manifest with changes. Missing or altered reports are rebuilt. Indexes are
computed each build and files are only written when their contents change.

## Install and read offline

Open https://jl-sec.github.io/CyberPulse-Daily/ in Safari on iPhone, tap Share,
choose Add to Home Screen, enable Open as Web App if offered and tap Add.
Launch the new icon once online. On desktop or Android use the browser’s
Install option where supported. No account or notification permission is needed.

The service worker is scoped to the project directory. It stores the landing
page, tracker, app assets and the latest briefing when you open the homepage.
Open older briefings and individual incident reports online to save them locally.
Publisher links require internet access. Browser storage can be cleared or evicted.
Navigation checks the network first. A saved copy is labelled when served offline.
The home view also refreshes on return after ten minutes away unless you are
searching or viewing an anchored section. There is no background polling.

For local testing, serve the repository over localhost using
`python3 -m http.server 8000 --bind 127.0.0.1` and open http://127.0.0.1:8000/.
After the worker activates, open a report, test a reload offline, reconnect and
check the refreshed homepage. A file URL does not support service workers.

## Report maps

The marker represents the report’s country, not an attack origin or precise
incident site. Use the country names or codes in `world.json`. Unmapped names
fall back to the text label. No geolocation, external map service or API key
is required. The simplified outlines and approximate label points are derived
from [Natural Earth](https://www.naturalearthdata.com/) public-domain 1:110m
land and admin-0 data. Coordinates are two units per degree from 180°W, 90°N.

Each mapped report includes an interactive globe. Drag it or use the arrow
keys, then tap the globe or press Home to return to the country.
After 0.5 seconds of inactivity the globe slowly sweeps 36 degrees each way
over a 60-second cycle. Going off screen or
hiding the tab suspends it. Reduced motion skips both automatic movements. Printing and browsers without canvas
or JavaScript use the flat map. The globe uses an orthographic projection
and embeds Natural Earth country boundaries and Antarctic outlines from
`globe.json` at the same scale as `world.json`. No tiles are fetched.

## Share a story or report

Open a story and choose Share, or use Share by a breach report’s title.
The device share sheet lists available apps. Browsers without native sharing
offer WhatsApp, email and copy link. With JavaScript disabled, copy the
Share link directly. CyberPulse does not send messages automatically.

Every build creates individual story pages under
`digests/YYYY/MM/YYYY-MM-DD-story-N.html`. Commit those pages with each
edition. Preserve existing story order when correcting a published edition
so shared links keep pointing to the same story. Each page includes its own
Open Graph headline, dated description and CyberPulse icon. Report previews
use the last timeline update. Preview appearance and caching vary by app.
If the public site moves, update SITE in build.py and rebuild.
