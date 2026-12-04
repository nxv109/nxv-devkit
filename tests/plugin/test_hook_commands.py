"""A plugin hook must never break the user's session: it has a timeout and exits quietly when its runtime is missing.

The plugin ships no hook today, so this checks nothing until one is added to `.claude-plugin/plugin.json`
(`hooks`) or `hooks/hooks.json`.
"""
import json
import os
import re
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNTIMES = ("python3", "python", "node", "ruby", "php")


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def hook_configs():
    manifest = os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json")
    configs = []
    if os.path.exists(manifest):
        declared = load_json(manifest).get("hooks")
        if isinstance(declared, str):
            configs.append(load_json(os.path.join(PLUGIN_ROOT, declared)))
        elif isinstance(declared, dict):
            configs.append({"hooks": declared})
    default_file = os.path.join(PLUGIN_ROOT, "hooks", "hooks.json")
    if os.path.exists(default_file):
        configs.append(load_json(default_file))
    return configs


def command_hooks():
    for config in hook_configs():
        for event, groups in (config.get("hooks") or {}).items():
            for group in groups:
                for hook in group.get("hooks", []):
                    if hook.get("type") == "command":
                        yield event, hook


def runtimes_called(command):
    return [r for r in RUNTIMES if re.search(rf"(^|[\s;&|(]){r}(\s|$)", command)]


class HookCommandTest(unittest.TestCase):
    def test_every_command_hook_has_a_timeout(self):
        for event, hook in command_hooks():
            with self.subTest(event=event, command=hook.get("command")):
                self.assertIsInstance(hook.get("timeout"), (int, float))

    def test_every_runtime_is_guarded(self):
        for event, hook in command_hooks():
            command = hook.get("command", "")
            for runtime in runtimes_called(command):
                with self.subTest(event=event, runtime=runtime):
                    self.assertRegex(
                        command, rf"command -v {runtime} >/dev/null 2>&1 \|\| exit 0",
                        f"guard the hook with `command -v {runtime} >/dev/null 2>&1 || exit 0;` so a "
                        f"machine without {runtime} keeps working",
                    )

    def test_guard_detection(self):
        self.assertEqual(runtimes_called('python3 "$ROOT/hooks/x.py"'), ["python3"])
        self.assertEqual(runtimes_called("command -v node >/dev/null 2>&1 || exit 0; node x.js"), ["node"])
        self.assertEqual(runtimes_called("echo nodejs-free"), [])


if __name__ == "__main__":
    unittest.main()
