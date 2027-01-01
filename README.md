# Time Study

Time Study generates native Apple Shortcuts for interval time logging across iPhone and Mac. Every interval, your iPhone plays a sound and opens an Ask for Input prompt. Entries append to plain text files in iCloud Drive so you can review the combined log on your Mac.

## iPhone only, no Mac needed

1. On your iPhone, open one of these links in Safari and add the shortcut. Choose how often you want to be asked, and whether you want a 5-second pause before the question. [Which one should I pick?](#choose-when-the-question-appears)

   | Ask me every | Question right away | Question after 5 seconds |
   | --- | --- | --- |
   | 15 minutes | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/15-minutes/Time%20Study.shortcut) | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/15-minutes-5-second-pause/Time%20Study.shortcut) |
   | 20 minutes | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/20-minutes/Time%20Study.shortcut) | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/20-minutes-5-second-pause/Time%20Study.shortcut) |
   | 25 minutes | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/25-minutes/Time%20Study.shortcut) | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/25-minutes-5-second-pause/Time%20Study.shortcut) |
   | 30 minutes | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/30-minutes/Time%20Study.shortcut) | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/30-minutes-5-second-pause/Time%20Study.shortcut) |
   | 60 minutes | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/60-minutes/Time%20Study.shortcut) | [Add](https://github.com/adonis-cyril/time-study/raw/main/iphone/60-minutes-5-second-pause/Time%20Study.shortcut) |
2. Enter your first and last study day when Shortcuts asks. Type each date as `YYYY-MM-DD`.
3. Take a screenshot of the third setup screen. It holds the last step.
4. Open **Shortcuts -> Automation**, filter by **Turned Off**, and turn on the Time Study times for the hours you are awake. Apple leaves every imported time off until you do this.
5. Optional. Add [Time Study Resume](https://github.com/adonis-cyril/time-study/raw/main/iphone/Time%20Study%20Resume.shortcut) too. Run it when you miss a question, type the time it appeared, and answer it late on the same day.

Your answers save in the Files app at **iCloud Drive -> Shortcuts -> Time Study iPhone.txt**. Late answers go to `Time Study iPhone Recovery.txt` in the same folder. The questions stop after your last study day. Delete the shortcut then to clear its times.

These files cover a full day in every timezone, so the list also shows times when you are asleep. Leave those off. The 25-minute version restarts once a day at midnight UTC, which makes one gap 15 minutes long. A date typed in another format keeps the shortcut silent, so add it again if you mistype one.

The Mac setup below also creates shortcuts named Time Study and Time Study Resume. Use one setup or the other.

## Choose when the question appears

Both versions play a sound at each interval. They differ in what happens next.

- **Right away.** The question opens with the sound. Choose this if the question shows up on your lock screen and you can answer it there.
- **After 5 seconds.** The sound plays first and the question opens 5 seconds later, so you have time to wake and unlock your iPhone. Choose this if the question disappears when you press the side button.

The author uses the 5-second pause on an iPhone 17 Pro Max. With Tap to Wake and Raise to Wake turned off, pressing the side button to wake the screen kept dismissing the question.

Not sure? Start with the right-away version and test it once with your phone locked. To add the pause later, open the shortcut in the Shortcuts app, add a **Wait** action, drag it directly below **Play Sound**, and set it to 5 seconds. Your times stay as they are.

## Easiest setup with a local AI agent

The fastest way to set up Time Study is with a downloaded, logged-in desktop coding agent on your Mac, such as Claude Code, the Codex desktop app or CLI, or Cursor. Use a local desktop agent rather than a browser chat because it needs terminal access to run `study.py`, open the signed `.shortcut` files on macOS, and read logs from iCloud Drive.

If you also enable **iPhone Mirroring** on your Mac (with both devices signed into the same Apple Account), the agent can toggle all the `Time Study Daily` automation switches on your iPhone with your permission while you watch, saving you from tapping dozens of switches by hand. You can also skip iPhone Mirroring and flip the switches manually on your iPhone.

Clone this repo on your Mac, open it in your desktop agent, and send a prompt like:

```text
Follow AGENTS.md to set up Time Study for me.
Start date: 2027-02-01
Duration: 7 days
Waking window: 06:00 to 19:00
Interval: 15 minutes
Pause before the question: 5 seconds
Timezone: Asia/Dubai
Use iPhone Mirroring to enable the Time Study Daily triggers on my iPhone after syncing.
```

## Requirements

The iPhone-only links above need only an iPhone. Everything below is for the Mac and iPhone setup, which adds custom hours, Mac logging and Resume.

- macOS 27 and iOS 27 (this setup needs both because `study.py` signs `.shortcut` files locally using macOS `shortcuts sign --mode anyone` with an authenticated Apple Account)
- Python 3.13 (standard library only)
- iCloud Drive and Shortcuts sync enabled on both devices
- Optional: iPhone Mirroring on macOS if you want an AI agent to enable the iPhone automation switches for you

## Generate shortcuts

Run `study.py` on macOS to build and sign your shortcuts.

```bash
python3 study.py --start 2027-02-01 --days 7 --from-time 06:00 --until 19:00 --interval 15 --timezone Asia/Dubai
```

Pass `--days` for a length in days, or pass an inclusive `--end` date (`--end 2027-02-07`). `--from-time` defaults to `06:00`, `--until` defaults to `19:00`, and `--interval` defaults to `15`. `--pause 5` waits 5 seconds between the sound and the question on the iPhone, and the default is no pause. Add `--dry-run` to write `dist/preview.txt` and skip signing without touching existing signed files.

Overnight windows, partial final intervals, and DST transition hours (ambiguous or missing local times) are rejected.

Generated files are written to `dist/`:

- `dist/Time Study Daily.shortcut` (signed scheduled iPhone shortcut with embedded time-of-day triggers)
- `dist/Time Study Resume.shortcut` (signed same-day recovery shortcut)
- `dist/Time Study.shortcut` (signed manual Mac shortcut)
- `dist/schedule.txt` (generated prompt times)

## Set up on Mac and iPhone

1. Open `dist/Time Study Daily.shortcut`, `dist/Time Study Resume.shortcut`, and `dist/Time Study.shortcut` on your Mac to import them into Shortcuts.
2. Verify all three shortcuts appear in Shortcuts on your iPhone through iCloud sync.
3. On your iPhone, open **Shortcuts -> Automation** and enable each `Time Study Daily` trigger switch on iPhone only. Apple leaves imported automation triggers disabled by default for security. Leave those switches off on your Mac so prompts fire once per interval.

Run `Time Study` manually on your Mac whenever you want to log from the keyboard.

## Behavior and limits

- `Time Study Daily` plays a sound and then opens Ask for Input, after the pause if you chose one.
- The schedule uses the device clock. Keep both devices in the selected timezone.
- Prompt delivery has no guarantee when the iPhone is locked, and prompts cannot run when the phone is powered off.
- There is no automatic cross-device handoff. Dismiss the phone prompt if you already logged that interval on your Mac.
- A built-in date guard stops prompts after the final study date. Remove `Time Study Daily` after your study ends to clear the registered triggers.

## Recover a dismissed prompt

If locking your phone dismisses a question, run **Time Study Resume** from Spotlight or Shortcuts and pick the missed end time for today. Cancel leaves the interval blank, and Done submits your answer. Choose only an elapsed, unanswered interval (the picker lists every scheduled time for today). A dismissed dialog cannot restore partially typed text.

## Read your logs

Answers save to iCloud Drive inside the `Shortcuts` folder:

- `Shortcuts/Time Study iPhone.txt` (scheduled iPhone responses)
- `Shortcuts/Time Study iPhone Recovery.txt` (same-day recovery responses)
- `Shortcuts/Time Study.tsv` (manual Mac responses)

Read the combined log from the project folder with the same interval in minutes. The reader includes all three files plus any sync-conflict copies and flags overlapping answers for review.

```bash
python3 read_log.py --interval 15
```

## Setup agents

See [AGENTS.md](AGENTS.md) for automated setup agent instructions.

## Build the iPhone-only files

Run `python3 universal.py` on a Mac to sign every interval, with and without the 5-second pause, and the Resume shortcut into `iphone/`. Pass minutes, such as `python3 universal.py 20`, to sign both versions of one interval.
