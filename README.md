# PC Health Report

A small Python tool that answers one question: **"Is this PC healthy?"**

> **Learning project.** I built this to practise IT support hardware checks. It is small on purpose, so I can explain every line. It is not a production monitoring tool.

## The idea

When a user says "my PC is slow", a support engineer looks at a few hardware numbers first. This tool checks the same 5 things and gives one verdict.

| # | Check | If it is bad, think about |
|---|---|---|
| 1 | CPU load | A busy program, malware |
| 2 | RAM used | Too many apps, not enough memory |
| 3 | Disk used | A full drive makes the PC slow |
| 4 | Battery | Low charge, not charging |
| 5 | Temperature | Dust, blocked airflow |

Each check is **OK**, **WARN** or **FAIL**. The whole PC is then **HEALTHY** (all OK), **WARNING** (any WARN) or **PROBLEM** (any FAIL). A check that cannot be read (for example no battery on a desktop) is **SKIP** and does not cause a problem.

## How to run

You need Python 3.8 or newer. No packages to install. Works on Windows and Linux.

```
python pchealth.py                  # run the 5 checks on this PC
python pchealth.py --ticket         # also print a helpdesk ticket note
python pchealth.py --simulate disk  # pretend the disk is full (for practice and demos)
```

`--simulate` takes `cpu`, `ram`, `disk`, `battery` or `temp`. Output marked `SIMULATED` is not a real problem. The exit code is 0 when HEALTHY and 1 otherwise, so a script can use it.

## Limits (the numbers)

| Check | WARN at | FAIL at |
|---|---|---|
| CPU, RAM, Disk | 75/80/80 % | 90 % |
| Temperature | 75 C | 90 C |
| Battery (not charging) | below 30 % | below 15 % |

They are set at the top of `pchealth.py` and are easy to change.

## Example (simulated disk problem)

```
[OK  ] 1. CPU load     0.0%
[OK  ] 2. RAM used     12.2% of 1.9 GB
[FAIL] 3. Disk used    95.0%, 12.0 GB free  (SIMULATED)
[SKIP] 4. Battery      no battery found (desktop PC?)
[SKIP] 5. Temperature  not available on this PC
VERDICT: PROBLEM
```

Real saved outputs are in [`sample/`](sample). The sample was run on a test machine with no battery or temperature sensor, so those two checks show SKIP.

## Demo video

https://github.com/user-attachments/assets/cd38e614-2061-4ad0-9feb-75852dc8e3b7

*84-second demo with voiceover. The simulated fault run is labelled SIMULATED on screen. The same file is in the `demo/` folder.*

## Tests

```
python -m unittest -v
```

5 small tests check the verdict logic and the limits.

## Honest limits

- It reads one moment in time. It keeps no history.
- Temperature is often not available to normal programs on Windows. Then it says SKIP.
- On Windows it uses PowerShell for CPU, battery and temperature. I tested the Linux paths here, the Windows commands are standard but less tested.

## Files

- `pchealth.py` - the whole tool (one file)
- `test_pchealth.py` - tests
- `WALKTHROUGH.md` - plain explanation of each part, with interview questions
- `sample/` - saved outputs
- `demo/` - demo video and its narration script
