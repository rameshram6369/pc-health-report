"""pchealth - a small PC health report for IT support.

Checks 5 things (CPU load, RAM, disk, battery, temperature), compares each
with a simple limit, and gives one verdict: HEALTHY, WARNING or PROBLEM.
Standard library only. Works on Windows and Linux.

Usage:
  python pchealth.py
  python pchealth.py --ticket
  python pchealth.py --simulate disk      (fake a problem, for practice/demo)
"""
import argparse
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import time

# Limits. (warn, problem) in percent, or degrees C for temperature.
LIMITS = {
    "cpu": (75, 90),
    "ram": (80, 90),
    "disk": (80, 90),
    "temp": (75, 90),
}
BATTERY_LOW = (30, 15)  # warn below 30%, problem below 15% (when not charging)

ADVICE = {
    "cpu": "High CPU. Open Task Manager (or top), sort by CPU, find the busy program. Check startup apps and malware scan.",
    "ram": "Memory is almost full. Close heavy programs, check startup apps, restart. Consider adding RAM.",
    "disk": "Disk is almost full. Run Disk Cleanup, empty the Recycle Bin, uninstall unused programs, move big files.",
    "battery": "Battery is low. Plug in the charger. If it drains fast even when new, check battery health report.",
    "temp": "PC is running hot. Clean dust from vents and fan, check airflow, do not use on a bed or sofa.",
}


def run(cmd):
    """Run a command, return its text output or '' if it fails."""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return out.stdout.strip()
    except Exception:
        return ""


def is_windows():
    return platform.system() == "Windows"


def cpu_percent():
    """CPU load in percent. Returns None if it cannot be read."""
    if is_windows():
        text = run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"])
        try:
            return float(text)
        except ValueError:
            return None
    try:
        # Read /proc/stat twice, one second apart, and compare.
        def read():
            parts = open("/proc/stat").readline().split()[1:]
            nums = [int(x) for x in parts]
            idle = nums[3] + nums[4]
            return idle, sum(nums)
        i1, t1 = read()
        time.sleep(1)
        i2, t2 = read()
        return round(100.0 * (1 - (i2 - i1) / max(t2 - t1, 1)), 1)
    except Exception:
        return None


def ram_percent():
    """(used percent, total GB) or (None, None)."""
    if is_windows():
        class MEM(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("tpage", ctypes.c_ulonglong), ("apage", ctypes.c_ulonglong),
                        ("tvirt", ctypes.c_ulonglong), ("avirt", ctypes.c_ulonglong),
                        ("ext", ctypes.c_ulonglong)]
        m = MEM()
        m.length = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return float(m.load), round(m.total / 1024 ** 3, 1)
    try:
        info = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":")
            info[k] = int(v.split()[0])  # kB
        used = 100.0 * (1 - info["MemAvailable"] / info["MemTotal"])
        return round(used, 1), round(info["MemTotal"] / 1024 ** 2, 1)
    except Exception:
        return None, None


def disk_percent():
    """(used percent, free GB) for the main drive."""
    path = os.environ.get("SystemDrive", "C:") + "\\" if is_windows() else "/"
    try:
        u = shutil.disk_usage(path)
        return round(100.0 * u.used / u.total, 1), round(u.free / 1024 ** 3, 1)
    except Exception:
        return None, None


def battery():
    """(percent, charging) or (None, None) if there is no battery (desktop)."""
    if is_windows():
        text = run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining,BatteryStatus | ConvertTo-Json"])
        try:
            d = json.loads(text)
            if isinstance(d, list):
                d = d[0]
            return float(d["EstimatedChargeRemaining"]), d["BatteryStatus"] in (2, 6, 7, 8, 9)
        except Exception:
            return None, None
    base = "/sys/class/power_supply"
    try:
        for name in sorted(os.listdir(base)):
            if name.startswith("BAT"):
                cap = float(open(f"{base}/{name}/capacity").read())
                status = open(f"{base}/{name}/status").read().strip()
                return cap, status in ("Charging", "Full")
    except Exception:
        pass
    return None, None


def temperature():
    """CPU temperature in C, or None. Many PCs do not expose it to normal programs."""
    if is_windows():
        text = run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature | Select-Object -First 1).CurrentTemperature"])
        try:
            return round(float(text) / 10 - 273.15, 1)
        except ValueError:
            return None
    try:
        base = "/sys/class/thermal"
        temps = [int(open(f"{base}/{z}/temp").read()) / 1000
                 for z in os.listdir(base) if z.startswith("thermal_zone")]
        return round(max(temps), 1) if temps else None
    except Exception:
        return None


def judge(value, key):
    """Compare one value with its limits: OK, WARN or FAIL."""
    warn, bad = LIMITS[key]
    if value >= bad:
        return "FAIL"
    if value >= warn:
        return "WARN"
    return "OK"


def judge_battery(pct, charging):
    if charging:
        return "OK"
    warn, bad = BATTERY_LOW
    if pct < bad:
        return "FAIL"
    if pct < warn:
        return "WARN"
    return "OK"


def collect(simulate=None):
    """Run all checks. Returns a list of (key, label, status, detail)."""
    cpu = cpu_percent()
    ram, ram_gb = ram_percent()
    disk, free_gb = disk_percent()
    bat, charging = battery()
    temp = temperature()
    sim = {
        "cpu": ("cpu", 96.0),
        "ram": ("ram", 94.0),
        "disk": ("disk", 95.0),
        "battery": ("battery", 9.0),
        "temp": ("temp", 92.0),
    }
    note = "  (SIMULATED)"
    if simulate == "cpu":
        cpu = 96.0
    elif simulate == "ram":
        ram = 94.0
    elif simulate == "disk":
        disk, free_gb = 95.0, 12.0
    elif simulate == "battery":
        bat, charging = 9.0, False
    elif simulate == "temp":
        temp = 92.0

    rows = []

    def tag(key):
        return note if simulate == key else ""

    if cpu is None:
        rows.append(("cpu", "CPU load", "SKIP", "could not read"))
    else:
        rows.append(("cpu", "CPU load", judge(cpu, "cpu"), f"{cpu}%{tag('cpu')}"))
    if ram is None:
        rows.append(("ram", "RAM used", "SKIP", "could not read"))
    else:
        rows.append(("ram", "RAM used", judge(ram, "ram"), f"{ram}% of {ram_gb} GB{tag('ram')}"))
    if disk is None:
        rows.append(("disk", "Disk used", "SKIP", "could not read"))
    else:
        rows.append(("disk", "Disk used", judge(disk, "disk"), f"{disk}%, {free_gb} GB free{tag('disk')}"))
    if bat is None:
        rows.append(("battery", "Battery", "SKIP", "no battery found (desktop PC?)"))
    else:
        state = "charging" if charging else "on battery"
        rows.append(("battery", "Battery", judge_battery(bat, charging), f"{bat}%, {state}{tag('battery')}"))
    if temp is None:
        rows.append(("temp", "Temperature", "SKIP", "not available on this PC"))
    else:
        rows.append(("temp", "Temperature", judge(temp, "temp"), f"{temp} C{tag('temp')}"))
    return rows


def verdict(rows):
    """One word for the whole PC. Any FAIL = PROBLEM, any WARN = WARNING."""
    states = [r[2] for r in rows]
    if "FAIL" in states:
        return "PROBLEM"
    if "WARN" in states:
        return "WARNING"
    return "HEALTHY"


def print_report(rows, simulate=None):
    print(f"PC Health Report  -  {platform.node()}  -  {time.strftime('%Y-%m-%d %H:%M')}")
    print(f"{platform.system()} {platform.release()}, {os.cpu_count()} CPU cores")
    print("-" * 60)
    for i, (key, label, status, detail) in enumerate(rows, 1):
        print(f"[{status:<4}] {i}. {label:<12} {detail}")
    print("-" * 60)
    v = verdict(rows)
    print(f"VERDICT: {v}")
    for key, label, status, detail in rows:
        if status in ("WARN", "FAIL"):
            print(f"  {label}: {ADVICE[key]}")
    if simulate:
        print(f"NOTE: the {simulate} problem above is SIMULATED, not real.")
    return v


def ticket_note(rows):
    v = verdict(rows)
    lines = [f"Subject: PC health check - {v}",
             f"Machine: {platform.node()} ({platform.system()} {platform.release()})",
             "Findings:"]
    for key, label, status, detail in rows:
        lines.append(f"- {label}: {status} ({detail})")
    bad = [r for r in rows if r[2] in ("WARN", "FAIL")]
    lines.append("Next step: " + (ADVICE[bad[0][0]] if bad else "None. No action needed."))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="PC health report")
    p.add_argument("--ticket", action="store_true", help="also print a helpdesk ticket note")
    p.add_argument("--simulate", choices=["cpu", "ram", "disk", "battery", "temp"],
                   help="fake a problem in one check (for practice and demos)")
    args = p.parse_args()
    rows = collect(args.simulate)
    v = print_report(rows, args.simulate)
    if args.ticket:
        print()
        print("--- ticket note ---")
        print(ticket_note(rows))
    sys.exit(0 if v == "HEALTHY" else 1)


if __name__ == "__main__":
    main()
