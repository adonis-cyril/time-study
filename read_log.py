"""Print all recorded answers and flag collisions without editing the originals."""

import argparse
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--interval", type=int, default=15)
interval = parser.parse_args().interval
if interval < 1:
    parser.error("Use a positive interval")
folder = (
    Path.home() / "Library/Mobile Documents/iCloud~is~workflow~my~workflows/Documents"
)
rows = defaultdict(list)
for pattern in ("Time Study*.tsv", "Time Study iPhone*.txt"):
    for path in folder.glob(pattern):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            try:
                stamp, answer = line.split("\t", 1)
                end = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
            except ValueError:
                print(f"Skipped malformed row in {path.name}", file=sys.stderr)
                continue
            rows[end].append((path.name, answer))
print("Start\tEnd\tSource\tActivity\tReview")
for end, replies in sorted(rows.items()):
    for source, answer in replies:
        print(
            end - timedelta(minutes=interval),
            end,
            source,
            answer,
            "overlap"
            if len(replies) > 1
            or any(
                other != end and abs(other - end) < timedelta(minutes=interval)
                for other in rows
            )
            else "",
            sep="\t",
        )
