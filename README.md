# CyberPulse Daily

[Open the archive](https://jl-sec.github.io/CyberPulse-Daily/)

Independent UK cybersecurity briefings. Dates refer to editions. Each article links to
the available evidence. Check current vendor guidance before acting.

## Publish an edition

1. Add a UTF-8 file named editions/YYYY-MM-DD.json using the existing entries as examples.
   Use a matching ISO date, an overview, a coverage note and one to six stories.
   Each story needs a topic, title, paragraphs and sources with label and HTTPS URL.
   Use plain text. Only include material suitable for public distribution.
2. Run `python3 build.py` from a clean checkout with Python 3.10 or newer.
   Review the homepage, new digest and navigation changes to the adjacent edition.
3. Commit the new JSON and all changed generated HTML together. GitHub Pages serves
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
