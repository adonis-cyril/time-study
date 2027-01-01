"""Generate a dated, local-time study and native Apple Shortcuts."""

import argparse
import os
import shutil
from contextlib import chdir
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from build import sign, study
from recover import recovery
from schedule import trigger


def parse(args=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", required=True, type=date.fromisoformat)
    span = p.add_mutually_exclusive_group(required=True)
    span.add_argument("--end", type=date.fromisoformat)
    span.add_argument("--days", type=int)
    p.add_argument("--interval", type=int, default=15)
    p.add_argument("--from-time", type=time.fromisoformat, default=time(6))
    p.add_argument("--until", type=time.fromisoformat, default=time(19))
    p.add_argument("--timezone", required=True)
    p.add_argument(
        "--pause",
        type=int,
        choices=range(61),
        metavar="SECONDS",
        default=0,
        help="wait between the sound and the question, 0 to 60 (default: 0)",
    )
    p.add_argument("--dry-run", action="store_true")
    opts = p.parse_args(args)
    if opts.end is not None:
        opts.days = (opts.end - opts.start).days + 1
    try:
        opts.zone = ZoneInfo(opts.timezone)
        opts.times = slots(opts)
    except (ValueError, OverflowError, ZoneInfoNotFoundError) as exc:
        p.error(str(exc))
    return opts


def slots(o):
    if o.days < 1 or o.interval < 1:
        raise ValueError("Duration and interval must be positive")
    if any(t.second or t.microsecond or t.tzinfo for t in (o.from_time, o.until)):
        raise ValueError("Use local HH:MM times")
    begin = datetime.combine(o.start, o.from_time, o.zone)
    finish = datetime.combine(o.start, o.until, o.zone)
    minutes = int((finish - begin).total_seconds() / 60)
    if minutes <= 0 or minutes % o.interval:
        raise ValueError("Use a same-day window divisible by interval")
    end = o.start + timedelta(days=o.days - 1)
    # Shortcuts repeats wall-clock times. Reject missing or ambiguous local hours.
    times = [
        begin + timedelta(minutes=i) for i in range(o.interval, minutes + 1, o.interval)
    ]
    for d in range((end - o.start).days + 1):
        for slot in times:
            moment = slot + timedelta(days=d)
            if moment.utcoffset() != moment.replace(fold=1).utcoffset():
                raise ValueError(f"Ambiguous or missing local time {moment}")
    return times


def plan(o):
    final = o.start + timedelta(days=o.days - 1)
    return (
        "\n".join(
            [
                f"{o.start} through {final} ({o.timezone})",
                f"{len(o.times)} daily, {len(o.times) * o.days} total",
                f"Pause after the sound: {o.pause} seconds",
                *[t.strftime("%H:%M") for t in o.times],
            ]
        )
        + "\n"
    )


def generate(o):
    out = Path("dist").resolve()
    out.mkdir(exist_ok=True)
    summary = plan(o)
    print(summary, end="")
    if o.dry_run:
        (out / "preview.txt").write_text(summary)
        return
    if not shutil.which("shortcuts"):
        raise SystemExit("Signing requires macOS Shortcuts")
    with TemporaryDirectory(dir=out) as tmp, chdir(tmp):
        sign("Time Study", study(o.start, o.days, o.interval))
        sign(
            "Time Study Daily",
            study(o.start, o.days, o.interval, "Time Study iPhone.txt", o.pause),
            [trigger(t) for t in o.times],
        )
        sign("Time Study Resume",recovery(o))
        Path("schedule.txt").write_text(summary)
        for file in Path.cwd().iterdir():
            os.replace(file, out / file.name)


if __name__ == "__main__":
    generate(parse())
