"""Build Time Study for Apple's Shortcuts app, without external dependencies."""

import plistlib
import subprocess
from datetime import timedelta
from pathlib import Path
from uuid import uuid4


def uid():
    return str(uuid4()).upper()


def action(kind, **params):
    params.setdefault("UUID", uid())
    return {
        "WFWorkflowActionIdentifier": "is.workflow.actions." + kind,
        "WFWorkflowActionParameters": params,
    }


def ref(step):
    return {
        "WFSerializationType": "WFTextTokenAttachment",
        "Value": {
            "Type": "ActionOutput",
            "OutputUUID": step["WFWorkflowActionParameters"]["UUID"],
            "OutputName": step["WFWorkflowActionParameters"]["CustomOutputName"],
        },
    }


def template(*parts):
    s = ""
    links = {}
    for p in parts:
        if isinstance(p, str):
            s += p
        else:
            offset = len(s.encode("utf-16-le")) // 2
            links[f"{{{offset}, 1}}"] = ref(p)["Value"]
            s += "\ufffc"
    return {
        "WFSerializationType": "WFTextTokenString",
        "Value": {"string": s, "attachmentsByRange": links},
    }


def sign(name, steps, triggers=(), *, questions=()):
    data = {
        "WFWorkflowName": name,
        "WFWorkflowActions": steps,
        "WFWorkflowTypes": [],
        "WFWorkflowInputContentItemClasses": [],
        "WFWorkflowImportQuestions": list(questions),
        "WFWorkflowIcon": {
            "WFWorkflowIconGlyphNumber": 59726,
            "WFWorkflowIconStartColor": 4282601983,
        },
        "WFWorkflowClientVersion": "724",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
    }
    if triggers:
        data["WFWorkflowTriggers"] = list(triggers)
    src = Path(name + ".unsigned.shortcut")
    src.write_bytes(plistlib.dumps(data, fmt=plistlib.FMT_BINARY))
    subprocess.run(
        [
            "shortcuts",
            "sign",
            "--mode",
            "anyone",
            "--input",
            str(src.resolve()),
            "--output",
            str(Path(name + ".shortcut").resolve()),
        ],
        check=True,
    )


def append(line, path):
    return action(
        "file.append",
        WFInput=template(line),
        WFFilePath=path,
        WFAppendFileWriteMode="Append",
        WFAppendOnNewLine=True,
    )


def timestamp():
    now = action("date", WFDateActionMode="Current Date", CustomOutputName="Started")
    stamp = action(
        "format.date",
        WFDate=template(now),
        WFDateFormatStyle="Custom",
        WFDateFormat="yyyy-MM-dd HH:mm",
        CustomOutputName="Time",
    )
    return now, stamp


def gate(value, pattern, steps):
    match = action(
        "text.match",
        text=template(value),
        WFMatchTextPattern=pattern,
        CustomOutputName="Match",
    )
    group = uid()
    first = action(
        "conditional",
        GroupingIdentifier=group,
        WFControlFlowMode=0,
        WFCondition=100,
        WFInput={"Type": "Variable", "Variable": ref(match)},
    )
    last = action("conditional", GroupingIdentifier=group, WFControlFlowMode=2)
    return [match, first, *steps, last]


def log_activity(stamp, prompt_text, path, pause=0):
    prompt = action(
        "ask",
        WFInputType="Text",
        WFAllowsMultilineText=False,
        WFAskActionPrompt=prompt_text,
        CustomOutputName="Activity",
    )
    clean = action(
        "text.replace",
        WFInput=template(prompt),
        WFReplaceTextFind=r"\s+",
        WFReplaceTextReplace=" ",
        WFReplaceTextRegularExpression=True,
        CustomOutputName="Answer",
    )
    line = action(
        "gettext",
        WFTextActionText=template(stamp, "\t", clean),
        CustomOutputName="Entry",
    )

    save = gate(clean, r"\S", [line, append(line, path)])
    # Waking a locked iPhone with the side button dismisses a prompt that is already open.
    wait = [action("delay", WFDelayTime=pause)] if pause else []
    return [action("nothing"), action("playsound"), *wait, prompt, clean, *save]


def study(start, length=7, interval=15, path="Time Study.tsv", pause=0):
    now, stamp = timestamp()
    days = "|".join((start + timedelta(days=i)).isoformat() for i in range(length))
    prompt = template(
        "Time Study · ", stamp, f"\nWhat did you do in the last {interval} minutes?"
    )
    ask = log_activity(stamp, prompt, path, pause)
    return [now, stamp, *gate(stamp, "^(?:" + days + ") ", ask), action("nothing")]
