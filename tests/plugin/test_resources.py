"""Free memory and disk check that /nxv:auto runs before a batch of parallel tasks."""
import os
import subprocess
import sys
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit import resources  # noqa: E402

CLI = os.path.join(PLUGIN_ROOT, "lib", "devkit", "resources.py")

MEMINFO = """MemTotal:       16000000 kB
MemFree:          400000 kB
MemAvailable:    2400000 kB
Buffers:          100000 kB
"""

VM_STAT = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                               10000.
Pages active:                            400000.
Pages inactive:                           30000.
Pages speculative:                        10000.
Pages wired down:                        100000.
"""


class ParseTest(unittest.TestCase):
    def test_meminfo_uses_available_not_free(self):
        self.assertEqual(resources.parse_meminfo(MEMINFO), 15)

    def test_meminfo_without_available_is_unknown(self):
        self.assertIsNone(resources.parse_meminfo("MemTotal: 16000000 kB\nMemFree: 400000 kB\n"))

    def test_vm_stat_counts_free_inactive_and_speculative_pages(self):
        total = 50000 * 16384 * 4
        self.assertEqual(resources.parse_vm_stat(VM_STAT, total), 25)

    def test_vm_stat_that_does_not_parse_is_unknown(self):
        self.assertIsNone(resources.parse_vm_stat("no such output", 1024))


class VerdictTest(unittest.TestCase):
    def test_thresholds(self):
        cases = [((50, 50), "ok"), ((20, 80), "ok"), ((19, 80), "low"), ((80, 10), "low"),
                 ((9, 80), "critical"), ((80, 0), "critical")]
        for (memory, disk), expected in cases:
            with self.subTest(memory=memory, disk=disk):
                self.assertEqual(resources.verdict(memory, disk), expected)

    def test_unknown_memory_leaves_the_disk_to_decide(self):
        self.assertEqual(resources.verdict(None, 50), "ok")
        self.assertEqual(resources.verdict(None, 15), "low")


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True)

    def test_prints_the_three_lines_for_this_machine(self):
        result = self.run_cli(PLUGIN_ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"\Amemory_free_pct=(\d+|unknown)\n"
                                        r"disk_free_pct=\d+\n"
                                        r"verdict=(ok|low|critical)\n\Z")

    def test_missing_path_exits_2_and_prints_no_verdict(self):
        result = self.run_cli(os.path.join(PLUGIN_ROOT, "no-such-dir"))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("cannot read disk usage", result.stderr)


if __name__ == "__main__":
    unittest.main()
