"""What the workflows run: put the profile into the look of the hour, then redraw live pieces.

    python scripts/refresh.py greeting|stats|3d|featured ... [--force]

When a new part of the day has begun in Kolkata (scripts/daypart.py) everything is redrawn together, whichever workflow notices it first.
`DAYPART=noon python scripts/refresh.py greeting --force` previews a look at any time.
"""
from __future__ import annotations
import datetime as dt
import os
import re
import sys
import time

import daypart


def main() -> None:
    wanted = [a for a in sys.argv[1:] if not a.startswith("-")]
    forced = os.environ.get("DAYPART")
    part = forced if forced in daypart.PARTS else daypart.at(dt.datetime.now(dt.timezone.utc))
    shown = re.search(r"<!-- THEME:(\w+) -->", daypart.README.read_text(encoding="utf-8"))
    switch = "--force" in sys.argv or not shown or shown.group(1) != part
    os.environ["DAYPART"] = part

    import bust
    import cards
    import city
    import featured
    import greeting
    from poster import panels, readme
    jobs = {"greeting": (greeting.main, "live"), "stats": (cards.main, "stats"), "3d": (city.main, "3d"), "featured": (featured.main, "featured")}
    if switch:
        print("theme:", shown and shown.group(1), "->", part)
        panels.build_themed()
        readme.main()                                        # writes the marker; featured.py fills in the projects after it
        wanted = list(jobs)
    for name in wanted:
        jobs[name][0]()
    text, now = daypart.README.read_text(encoding="utf-8"), int(time.time())
    for group in ["theme"] if switch else [jobs[name][1] for name in wanted]:
        text = bust.bump(text, group, now)
    daypart.README.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
