"""Build signed iPhone-only shortcuts with a study window set during import."""

import sys
from contextlib import chdir
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from build import action, gate, log_activity, ref, sign, template, timestamp, uid
from schedule import trigger

INTERVALS = (15, 20, 25, 30, 60)
PAUSES = (0, 5)
NAME = "Time Study"
RESUME = "Time Study Resume"
SCREENSHOT = (
    "Take a screenshot of this page, then tap Done. Next, open Shortcuts and tap Automation. "
    "Filter by Turned Off. Turn on the Time Study times for the hours you are awake. "
    "The questions start on your first study day."
)
# WFCondition codes for numeric If actions.
AT_LEAST = 3
AT_MOST = 1

# Validate both fields before numeric conversion. A skipped or invalid setup stays silent.
LEAP_YEAR = r"(?:[0-9]{2}(?:0[48]|[2468][048]|[13579][26])|(?:[02468][048]|[13579][26])00)"
ISO_DATE = (
    r"(?!(?:0000)-)(?:[0-9]{4}-(?:"
    r"(?:0[1-9]|1[0-2])-(?:0[1-9]|1[0-9]|2[0-8])|"
    r"(?:0[13-9]|1[0-2])-(?:29|30)|(?:0[13578]|1[02])-31)"
    rf"|{LEAP_YEAR}-02-29)"
)


def triggers(interval):
    # Only the time of day recurs. Use the same UTC anchor for every slot.
    # 25 does not divide a day, so that grid has one 15-minute step at midnight UTC.
    midnight = datetime(2001, 1, 1, tzinfo=UTC)
    return [trigger(midnight + timedelta(minutes=m)) for m in range(0, 1440, interval)]


def date_number(field, label):
    digits = action(
        "text.replace",
        WFInput=template(field),
        WFReplaceTextFind="-",
        WFReplaceTextReplace="",
        CustomOutputName=label + " digits",
    )
    return digits, action("number", WFNumberActionNumber=ref(digits), CustomOutputName=label)


def compare(today, condition, bound, steps):
    group = uid()
    first = action(
        "conditional",
        GroupingIdentifier=group,
        WFControlFlowMode=0,
        WFInput={"Type": "Variable", "Variable": ref(today)},
        WFCondition=condition,
        WFNumberValue=ref(bound),
    )
    return [first, *steps, action("conditional", GroupingIdentifier=group, WFControlFlowMode=2)]


def universal(interval, pause=0):
    """Return the native actions and their index-based import questions."""
    start = action("gettext", WFTextActionText="", CustomOutputName="First day")
    end = action("gettext", WFTextActionText="", CustomOutputName="Last day")
    dates = action(
        "gettext", WFTextActionText=template(start, "/", end), CustomOutputName="Study dates"
    )
    note = action("gettext", WFTextActionText="", CustomOutputName="Setup note")
    now, stamp = timestamp()
    stamp["WFWorkflowActionParameters"]["WFLocale"] = "en_US_POSIX"
    local_day = action(
        "format.date",
        WFDate=template(now),
        WFDateFormatStyle="Custom",
        WFDateFormat="yyyyMMdd",
        WFLocale="en_US_POSIX",
        CustomOutputName="Local day",
    )
    today = action("number", WFNumberActionNumber=ref(local_day), CustomOutputName="Today")
    start_digits, lower = date_number(start, "Start")
    end_digits, upper = date_number(end, "End")
    ask = log_activity(
        stamp,
        f"What did you do in the last {interval} minutes?",
        "Time Study iPhone.txt",
        pause,
    )
    inside = compare(today, AT_LEAST, lower, compare(today, AT_MOST, upper, ask))
    checked = [now, stamp, local_day, today, start_digits, lower, end_digits, upper, *inside]
    steps = [
        start,
        end,
        note,
        dates,
        *gate(dates, rf"^{ISO_DATE}/{ISO_DATE}$", checked),
        action("nothing"),
    ]
    questions = [
        {
            "Category": "Parameter",
            "ActionIndex": steps.index(field),
            "ParameterKey": "WFTextActionText",
            "Text": prompt,
            "DefaultValue": default,
        }
        for field, prompt, default in (
            (start, "Enter the first study day as YYYY-MM-DD, for example 2027-02-01.", ""),
            (end, "Enter the last study day as YYYY-MM-DD. This day is included.", ""),
            (note, SCREENSHOT, "I took a screenshot"),
        )
    ]
    return steps, questions


def resume():
    """Ask which time was missed, then log an answer against that time today."""
    now, day = timestamp()
    params = day["WFWorkflowActionParameters"]
    params.update(WFDateFormat="yyyy-MM-dd", WFLocale="en_US_POSIX")
    missed = action(
        "ask",
        WFInputType="Text",
        WFAllowsMultilineText=False,
        WFAskActionPrompt="Which question did you miss today? Type its time, like 10:15 or 16:30.",
        CustomOutputName="Missed",
    )
    slot = action("gettext", WFTextActionText=template(day, " ", missed), CustomOutputName="Slot")
    prompt = template("What were you doing before ", missed, "?")
    ask = log_activity(slot, prompt, "Time Study iPhone Recovery.txt")
    # The first two steps of a scheduled prompt are only a sound, which a manual run does not need.
    checked = [slot, *ask[2:]]
    return [now, day, missed, *gate(missed, r"^(?:[01]?[0-9]|2[0-3]):[0-5][0-9]$", checked)]


def publish(folder, name, *build, **extra):
    """Publish only the signed file after signing succeeds. Shortcuts uses the file name."""
    out = Path(folder).resolve()
    out.mkdir(parents=True, exist_ok=True)
    file = name + ".shortcut"
    with TemporaryDirectory(dir=out) as tmp, chdir(tmp):
        sign(name, *build, **extra)
        return Path(file).replace(out / file)


def generate(interval=15, pause=0):
    steps, questions = universal(interval, pause)
    folder = f"iphone/{interval}-minutes" + (f"-{pause}-second-pause" if pause else "")
    return publish(folder, NAME, steps, triggers(interval), questions=questions)


def generate_resume():
    return publish("iphone", RESUME, resume())


if __name__ == "__main__":
    minutes = [int(arg) for arg in sys.argv[1:]]
    for interval in minutes or INTERVALS:
        for pause in PAUSES:
            print(generate(interval, pause))
    if not minutes:
        print(generate_resume())
