import plistlib
import re
import unittest
from contextlib import chdir
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

from universal import INTERVALS, generate, resume, triggers, universal


def links(value):
    if isinstance(value, dict):
        if "OutputUUID" in value:
            yield value
        for part in value.values():
            yield from links(part)
    elif isinstance(value, list):
        for part in value:
            yield from links(part)


class UniversalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Exercise the real binary plist writer without needing Apple credentials.
        def capture(command, *, check):
            if not check or command[:4] != ["shortcuts", "sign", "--mode", "anyone"]:
                raise AssertionError(command)
            src = Path(command[command.index("--input") + 1])
            src.rename(command[command.index("--output") + 1])

        with TemporaryDirectory() as tmp, chdir(tmp), patch("build.subprocess.run", capture):
            path = generate()
            cls.data = plistlib.loads(path.read_bytes())
        cls.index_actions()

    @classmethod
    def index_actions(cls):
        cls.steps = cls.data["WFWorkflowActions"]
        cls.params = [s["WFWorkflowActionParameters"] for s in cls.steps]
        cls.named = {p["CustomOutputName"]: p for p in cls.params if "CustomOutputName" in p}

    def test_daily_triggers(self):
        triggers = self.data["WFWorkflowTriggers"]
        self.assertEqual(len(triggers), 96)
        self.assertEqual({t["WFTriggerIdentifier"] for t in triggers}, {"WFTimeOfDayTrigger"})
        self.assertEqual(len({UUID(t["WFTriggerUUID"]) for t in triggers}), 96)
        slots = [t["WFTriggerSerializedParameters"]["WFTime"] for t in triggers]
        self.assertEqual(
            slots, [datetime(2001, 1, 1) + timedelta(minutes=15 * i) for i in range(96)]
        )

    def test_every_interval_covers_a_day(self):
        for interval in INTERVALS:
            slots = [t["WFTriggerSerializedParameters"]["WFTime"] for t in triggers(interval)]
            gaps = [b - a for a, b in pairwise(slots)]
            self.assertEqual(set(gaps), {timedelta(minutes=interval)})
            wrap = slots[0] + timedelta(days=1) - slots[-1]
            self.assertTrue(timedelta(0) < wrap <= timedelta(minutes=interval))

    def test_resume_checks_the_time_and_logs_to_recovery(self):
        steps = resume()
        params = [s["WFWorkflowActionParameters"] for s in steps]
        seen = set()
        for p in params:
            for link in links(p):
                self.assertIn(link["OutputUUID"], seen)
            seen.add(p["UUID"])
        pattern = next(p["WFMatchTextPattern"] for p in params if "WFMatchTextPattern" in p)
        for value in ("9:05", "10:15", "23:45"):
            self.assertRegex(value, pattern)
        for value in ("", "24:00", "10.15", "10:75"):
            self.assertNotRegex(value, pattern)
        path = next(p["WFFilePath"] for p in params if "WFFilePath" in p)
        self.assertEqual(path, "Time Study iPhone Recovery.txt")

    def test_output_references(self):
        seen = {}
        for p in self.params:
            for link in links(p):
                self.assertEqual(link["Type"], "ActionOutput")
                name = seen[link["OutputUUID"]]
                if name is not None:
                    self.assertEqual(name, link["OutputName"])
            self.assertNotIn(p["UUID"], seen)
            seen[p["UUID"]] = p.get("CustomOutputName")

    def test_questions_target_date_fields(self):
        questions = self.data["WFWorkflowImportQuestions"]
        self.assertEqual(len(questions), 3)
        note = questions[2]
        self.assertEqual(self.params[note["ActionIndex"]]["CustomOutputName"], "Setup note")
        for words in ("screenshot", "Automation", "Turned Off", "Time Study"):
            self.assertIn(words, note["Text"])
        self.assertTrue(note["DefaultValue"])
        for q, name in zip(questions[:2], ["First day", "Last day"]):
            self.assertEqual(q["Category"], "Parameter")
            self.assertIn("YYYY-MM-DD", q["Text"])
            self.assertEqual(q["DefaultValue"], "")
            index = q["ActionIndex"]
            self.assertGreaterEqual(index, 0)
            self.assertEqual(
                self.steps[index]["WFWorkflowActionIdentifier"], "is.workflow.actions.gettext"
            )
            field = self.params[index]
            self.assertEqual(UUID(field["UUID"]), UUID(self.named[name]["UUID"]))
            self.assertEqual(q["ParameterKey"], "WFTextActionText")
            self.assertEqual(field[q["ParameterKey"]], "")

    def test_invalid_or_skipped_dates_stay_silent(self):
        dates = self.named["Study dates"]
        fields = dates["WFTextActionText"]["Value"]["attachmentsByRange"]
        self.assertEqual(fields["{0, 1}"]["OutputName"], "First day")
        self.assertEqual(fields["{2, 1}"]["OutputName"], "Last day")
        match = next(p for p in self.params if "WFMatchTextPattern" in p)
        self.assertEqual(next(links(match))["OutputUUID"], dates["UUID"])
        pattern = re.compile(match["WFMatchTextPattern"])
        for value in ("2028-02-29", "2026-12-31", "2000-02-29"):
            self.assertTrue(pattern.search(f"{value}/{value}"))
        for value in ("", "2027-2-01", "2027-02-29", "2100-02-29", "2027-04-31", "2027-13-01"):
            self.assertFalse(pattern.search(f"{value}/2027-12-31"))
            self.assertFalse(pattern.search(f"2027-01-01/{value}"))

    def test_dates_become_ordered_numbers(self):
        self.assertEqual(self.named["Local day"]["WFDateFormat"], "yyyyMMdd")
        self.assertEqual(self.named["Time"]["WFDateFormat"], "yyyy-MM-dd HH:mm")
        for name in ("Time", "Local day"):
            self.assertEqual(next(links(self.named[name]))["OutputName"], "Started")
        for name, source in [("Start", "First day"), ("End", "Last day")]:
            digits = self.named[name + " digits"]
            self.assertEqual(next(links(digits))["OutputName"], source)
            self.assertEqual(
                (digits["WFReplaceTextFind"], digits["WFReplaceTextReplace"]), ("-", "")
            )
        for name, source in [
            ("Today", "Local day"),
            ("Start", "Start digits"),
            ("End", "End digits"),
        ]:
            self.assertEqual(
                next(links(self.named[name]["WFNumberActionNumber"]))["OutputName"], source
            )

    def test_optional_pause_sits_between_sound_and_question(self):
        def kinds(pause):
            steps, _ = universal(15, pause)
            return [s["WFWorkflowActionIdentifier"].split(".")[-1] for s in steps], steps

        plain, _ = kinds(0)
        self.assertNotIn("delay", plain)
        paused, steps = kinds(5)
        i = paused.index("delay")
        self.assertEqual(paused[i - 1 : i + 2], ["playsound", "delay", "ask"])
        self.assertEqual(steps[i]["WFWorkflowActionParameters"]["WFDelayTime"], 5)
        self.assertEqual(paused[:i] + paused[i + 1 :], plain)

    def test_inclusive_date_guards(self):
        stack = []
        protected = {}
        for step, p in zip(self.steps, self.params):
            kind = step["WFWorkflowActionIdentifier"].removeprefix("is.workflow.actions.")
            if kind == "conditional":
                if p["WFControlFlowMode"] == 0:
                    stack.append(p)
                else:
                    self.assertEqual(p["WFControlFlowMode"], 2)
                    self.assertEqual(stack.pop()["GroupingIdentifier"], p["GroupingIdentifier"])
            if kind in ("playsound", "ask", "file.append"):
                protected[kind] = stack.copy()
        self.assertFalse(stack)
        self.assertEqual(list(protected), ["playsound", "ask", "file.append"])
        guards = protected["ask"]
        self.assertEqual(protected["playsound"], guards)
        self.assertEqual(protected["file.append"][:-1], guards)
        self.assertEqual([p["WFCondition"] for p in guards], [100, 3, 1])
        for p in guards[1:]:
            self.assertEqual(p["WFInput"]["Type"], "Variable")
            self.assertEqual(next(links(p["WFInput"]))["OutputName"], "Today")
        self.assertEqual(
            [next(links(p["WFNumberValue"]))["OutputName"] for p in guards[1:]], ["Start", "End"]
        )
        matches = [p for p in self.params if "WFMatchTextPattern" in p]
        save = protected["file.append"][-1]
        self.assertEqual(save["WFCondition"], 100)
        self.assertEqual(
            [next(links(p))["OutputUUID"] for p in (guards[0], save)], [m["UUID"] for m in matches]
        )
        self.assertEqual(matches[-1]["WFMatchTextPattern"], r"\S")
        self.assertEqual(next(links(matches[-1]))["OutputName"], "Answer")

    def test_prompt_and_log(self):
        self.assertEqual(
            self.named["Activity"]["WFAskActionPrompt"],
            "What did you do in the last 15 minutes?",
        )
        clean = self.named["Answer"]
        self.assertEqual(next(links(clean))["OutputName"], "Activity")
        self.assertTrue(clean["WFReplaceTextRegularExpression"])
        self.assertEqual(clean["WFReplaceTextFind"], r"\s+")
        self.assertEqual(clean["WFReplaceTextReplace"], " ")
        line = self.named["Entry"]["WFTextActionText"]
        self.assertEqual(line["Value"]["string"], "\ufffc\t\ufffc")
        fields = line["Value"]["attachmentsByRange"]
        self.assertEqual(fields["{0, 1}"]["OutputName"], "Time")
        self.assertEqual(fields["{2, 1}"]["OutputName"], "Answer")
        append = next(p for p in self.params if "WFFilePath" in p)
        self.assertEqual(append["WFFilePath"], "Time Study iPhone.txt")
        self.assertEqual(append["WFAppendFileWriteMode"], "Append")
        self.assertTrue(append["WFAppendOnNewLine"])
        self.assertEqual(next(links(append))["OutputName"], "Entry")
