"""Reopen a missed interval without changing existing automations."""

from build import action, gate, study, template, timestamp


def recovery(o):
    now, stamp = timestamp()
    stamp["WFWorkflowActionParameters"]["WFDateFormat"] = "yyyy-MM-dd"
    listing = action(
        "gettext",
        WFTextActionText="\n".join(t.strftime("%H:%M") for t in o.times),
        CustomOutputName="Times",
    )
    split = action(
        "text.split",
        text=template(listing),
        WFTextSeparator="New Lines",
        CustomOutputName="End times",
    )
    pick = action(
        "choosefromlist",
        WFInput=template(split),
        WFChooseFromListActionPrompt="When did the missed interval end today?",
        WFChooseFromListActionSelectMultiple=False,
        CustomOutputName="End",
    )
    end = action(
        "gettext", WFTextActionText=template(stamp, " ", pick), CustomOutputName="Slot"
    )
    steps = study(o.start, o.days, o.interval, "Time Study iPhone Recovery.txt")
    prompt, clean = steps[6:8]
    entry = steps[10]
    prompt["WFWorkflowActionParameters"]["WFAskActionPrompt"] = template(
        "Time Study · ",
        end,
        f"\nWhat did you do in those {o.interval} minutes?\nCancel to skip · Done to submit",
    )
    entry["WFWorkflowActionParameters"]["WFTextActionText"] = template(end, "\t", clean)
    pattern = (
        steps[2]["WFWorkflowActionParameters"]["WFMatchTextPattern"].rstrip() + "$"
    )
    return [
        now,
        stamp,
        *gate(stamp, pattern, [listing, split, pick, end, *steps[6:-2]]),
        action("nothing"),
    ]
