from datetime import UTC

from build import uid


def trigger(when):
    return {
        "WFTriggerIdentifier": "WFTimeOfDayTrigger",
        "WFTriggerSerializedParameters": {
            "WFTime": when.astimezone(UTC).replace(tzinfo=None)
        },
        "WFTriggerUUID": uid(),
    }
