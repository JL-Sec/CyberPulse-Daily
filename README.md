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
out approximate dates in prose. The final event sets the last update and
sort order. Set `reviewed` to the UK date the evidence was checked. Do not
advance a timeline just because another day has passed.

Use Confirmed for a checked primary statement, Reported for journalism,
Alleged for unverified claims and Unknown for insufficient evidence. Qualify
attribution separately. Use Unknown for undisclosed facts. Optional `attack`
is an analyst mapping to a supported MITRE ATT&CK technique such as T1078.
Keep lessons defensive. Never publish personal records or leaked material.

In an edition story, use `incident` with the matching slug to link both ways.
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
