# Walkthrough (so I can explain every part)

## The flow in one line
Read 5 numbers -> compare each with a limit -> worst result decides the verdict -> print advice.

## Parts of `pchealth.py`
- `LIMITS`, `BATTERY_LOW`: the warn and fail numbers. Change them here.
- `cpu_percent()`: on Linux reads `/proc/stat` twice, one second apart, and works out how busy the CPU was. On Windows asks PowerShell for `LoadPercentage`.
- `ram_percent()`: Linux reads `/proc/meminfo` (`MemAvailable`). Windows calls `GlobalMemoryStatusEx`.
- `disk_percent()`: `shutil.disk_usage` on `C:\` or `/`.
- `battery()`: Linux `/sys/class/power_supply/BAT*`. Windows `Win32_Battery`. No battery returns `None` (SKIP).
- `temperature()`: Linux `/sys/class/thermal`. Windows `MSAcpi_ThermalZoneTemperature`, which many PCs do not provide.
- `judge()`, `judge_battery()`: turn a number into OK, WARN or FAIL. A charging battery is always OK.
- `verdict()`: any FAIL = PROBLEM, else any WARN = WARNING, else HEALTHY. SKIP is ignored.
- `--simulate`: replaces one reading with a fake bad value so I can show a problem safely. Output says SIMULATED.
- `--ticket`: prints a note for a helpdesk ticket.

## Interview questions
1. **What did you build?** A small Python script that checks CPU, RAM, disk, battery and temperature and says healthy, warning or problem, with the next step.
2. **Why these 5 checks?** They are the first hardware things a service desk looks at for "my PC is slow" or "my laptop is hot".
3. **What if the PC has no battery?** The check is SKIP, not a failure.
4. **Why is the disk limit 80 and 90 percent?** A nearly full drive slows Windows down. 80 is an early warning, 90 needs action. They are my simple choice and easy to change.
5. **Why simulate?** I cannot break my own hardware for a demo. The flag fakes one bad reading and labels it SIMULATED so nobody is misled.
6. **What would you improve?** Save history to a file, check disk health (SMART), list the top programs using CPU and RAM.
7. **Is this a real monitoring tool?** No. It is a learning project for one-time checks.
