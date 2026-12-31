import re
import unittest
from datetime import datetime

from build import study
from schedule import trigger
from study import parse

BASE = "--timezone Asia/Dubai --start 2027-01-01 "


class ScheduleTests(unittest.TestCase):
    def test_daily(self):
        a = parse((BASE + "--days 7").split())
        b = parse((BASE + "--end 2027-01-07").split())
        self.assertEqual(a.times, b.times)
        self.assertEqual(len(set(a.times)) * b.days, 364)
        times = [trigger(t)["WFTriggerSerializedParameters"]["WFTime"] for t in a.times]
        self.assertEqual(times[0], datetime(2027, 1, 1, 2, 15))
        self.assertEqual(times[-1], datetime(2027, 1, 1, 15))

    def test_leap(self):
        a = parse(
            [
                "--timezone",
                "UTC",
                "--start",
                "2028-02-29",
                "--end",
                "2028-03-01",
                "--interval",
                "30",
            ]
        )
        steps = study(a.start, a.days, a.interval)
        pattern = steps[2]["WFWorkflowActionParameters"]["WFMatchTextPattern"]
        self.assertTrue(re.match(pattern, "2028-02-29 12:30"))
        self.assertTrue(re.match(pattern, "2028-03-01 12:30"))
        self.assertFalse(re.match(pattern, "2028-03-02 12:30"))
        self.assertIn("30 minutes", str(steps))

    def test_invalid(self):
        for bad in [
            "--days 0",
            "--days 1 --interval 0",
            "--days 1 --interval 17",
            "--end 2026-12-31",
            "--days 1 --until 04:00",
        ]:
            with self.assertRaises(SystemExit):
                parse((BASE + bad).split())

    def test_recovery_links(self):
        from recover import recovery

        opts = parse((BASE + "--days 7").split())
        actions = recovery(opts)
        seen = set()

        def visit(value):
            if isinstance(value, dict):
                if "OutputUUID" in value:
                    self.assertIn(value["OutputUUID"], seen)
                for part in value.values():
                    visit(part)

        for item in actions:
            p = item["WFWorkflowActionParameters"]
            visit(p)
            seen.add(p["UUID"])
        self.assertIn("Time Study iPhone Recovery.txt", str(actions))
