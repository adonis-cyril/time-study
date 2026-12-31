# Time Study

Time Study generates Apple Shortcuts for interval time logging across iPhone and Mac. Every interval, your iPhone plays a sound and opens an Ask for Input prompt. Entries append to plain text files in iCloud Drive so you can review the combined log on your Mac.

## Requirements

- macOS 27 and iOS 27
- Python 3.13 (standard library only)
- iCloud Drive and Shortcuts sync enabled on both devices

## Generate shortcuts

Run `study.py` on macOS to build and sign your shortcuts.

```bash
python3 study.py --start 2027-02-01 --days 7 --from-time 06:00 --until 19:00 --interval 15 --timezone Asia/Dubai
```

Pass `--days` for a length in days, or pass an inclusive `--end` date (`--end 2027-02-07`). Add `--dry-run` to preview the build and skip signing.

Generated files are written to `dist/`.

- `dist/Time Study Daily.shortcut` is the signed scheduled iPhone shortcut.
- `dist/Time Study.shortcut` is the signed manual Mac shortcut.
- `dist/schedule.txt` lists the generated prompt times.

## Set up on Mac and iPhone

1. Open `dist/Time Study Daily.shortcut`, `dist/Time Study Resume.shortcut` and `dist/Time Study.shortcut` on your Mac to import them into Shortcuts.
2. Verify all three shortcuts appear in Shortcuts on your iPhone through iCloud sync.
3. Open `Time Study Daily` on your iPhone and enable each daily trigger switch on iPhone only. Leave those switches off on your Mac so prompts fire once per interval.

Run `Time Study` manually on your Mac whenever you want to log from the keyboard.

## Behavior and limits

- `Time Study Daily` plays a sound and then opens Ask for Input.
- Prompt delivery has no guarantee when the iPhone is locked, and prompts cannot run when the phone is powered off.
- The default setup has no automatic cross-device handoff. Dismiss the phone prompt if you already logged that interval on your Mac.
- A prompt date guard stops prompts after the final study date. Remove the `Time Study Daily` triggers afterward to clear the registered schedule.

## Read your logs

Answers save to iCloud Drive inside the `Shortcuts` folder.

- `Shortcuts/Time Study iPhone.txt` stores scheduled iPhone responses.
- `Shortcuts/Time Study.tsv` stores manual Mac responses.

Read the combined log from the project folder with the same interval in minutes.

```bash
python3 read_log.py --interval 15
```

## Setup agents

See [AGENTS.md](AGENTS.md) for automated setup agent instructions.

## Recover a dismissed prompt

If locking your phone dismisses a question, run **Time Study Resume** from Spotlight or Shortcuts. Select the missed end time for today. Cancel leaves the interval blank. Done submits your answer. Choose only an elapsed, unanswered interval. The picker includes every scheduled time for today.

The recovery file is `Shortcuts/Time Study iPhone Recovery.txt`. The reader includes it and flags overlapping answers for review. A dismissed dialog cannot restore partially typed text.

The schedule uses the device clock. Keep both devices in the selected timezone. Overnight windows and partial final intervals are rejected. Dry runs write `dist/preview.txt` and leave signed files untouched.
