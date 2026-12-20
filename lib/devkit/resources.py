"""Free memory and free disk as a share of the total, with a verdict for a run that starts work in parallel.

`/nxv:auto` runs this before each batch of parallel tasks: `ok` allows a full batch, `low`
(under 20% free) means clean up finished worktrees and start nothing new in parallel, `critical`
(under 10% free) means one task at a time in the main checkout.

Prints three `key=value` lines. Memory that cannot be read on this platform prints `unknown` and
the verdict comes from the disk alone.
Python 3.9 compatible, stdlib only.
"""
import ctypes
import re
import shutil
import subprocess
import sys

LOW_PCT = 20
CRITICAL_PCT = 10


def percent(free, total):
    return int(free * 100 // total) if total else None


def parse_meminfo(text):
    """Linux /proc/meminfo -> free percent, or None when a field is missing."""
    fields = dict(re.findall(r"^(\w+):\s+(\d+)", text, re.MULTILINE))
    if "MemAvailable" not in fields or "MemTotal" not in fields:
        return None
    return percent(int(fields["MemAvailable"]), int(fields["MemTotal"]))


def parse_vm_stat(text, total_bytes):
    """macOS `vm_stat` output plus `hw.memsize` -> free percent, or None when it does not parse."""
    page = re.search(r"page size of (\d+) bytes", text)
    pages = dict(re.findall(r"^Pages (free|inactive|speculative):\s+(\d+)", text, re.MULTILINE))
    if not page or "free" not in pages:
        return None
    reclaimable = sum(int(count) for count in pages.values())
    return percent(reclaimable * int(page.group(1)), total_bytes)


def windows_memory_pct():
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return percent(status.ullAvailPhys, status.ullTotalPhys)


def memory_free_pct():
    try:
        if sys.platform.startswith("linux"):
            with open("/proc/meminfo", encoding="ascii") as handle:
                return parse_meminfo(handle.read())
        if sys.platform == "darwin":
            total = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True))
            return parse_vm_stat(subprocess.check_output(["vm_stat"], text=True), total)
        if sys.platform in ("win32", "cygwin"):
            return windows_memory_pct()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None


def disk_free_pct(path):
    usage = shutil.disk_usage(path)
    return percent(usage.free, usage.total)


def verdict(memory_pct, disk_pct):
    lowest = min(value for value in (memory_pct, disk_pct) if value is not None)
    if lowest < CRITICAL_PCT:
        return "critical"
    return "low" if lowest < LOW_PCT else "ok"


def main(argv):
    path = argv[1] if len(argv) > 1 else "."
    try:
        disk = disk_free_pct(path)
    except OSError as error:
        print(f"error: cannot read disk usage of {path}: {error.strerror}", file=sys.stderr)
        return 2
    memory = memory_free_pct()
    print(f"memory_free_pct={'unknown' if memory is None else memory}")
    print(f"disk_free_pct={disk}")
    print(f"verdict={verdict(memory, disk)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
