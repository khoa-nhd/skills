import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
INSTALL = str(SKILL / "scripts" / "install.py")
GM_ENTRY = {"matcher": "startup", "hooks": [{"type": "command", "command": "python x/gm.py session-start"}]}


def run_install(cfg, *args):
    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(cfg)}
    return subprocess.run([sys.executable, INSTALL, *args], env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=60)


def settings(cfg):
    return json.loads((Path(cfg) / "settings.json").read_text(encoding="utf-8"))


def ours(entries):
    return [e for e in entries if any("op.py session-start" in h["command"] for h in e["hooks"])]


class Install(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self._tmp.name)

    def tearDown(self):
        run_install(self.cfg, "--uninstall")  # remove the link before deleting the temp folder
        self._tmp.cleanup()

    def test_install_creates_link_and_hook(self):
        result = run_install(self.cfg)
        self.assertEqual(result.returncode, 0, result.stderr)
        link = self.cfg / "skills" / "overall-project"
        self.assertTrue((link / "scripts" / "op.py").exists())
        self.assertTrue((link / "SKILL.md").exists())
        entries = settings(self.cfg)["hooks"]["SessionStart"]
        self.assertEqual(len(ours(entries)), 1)
        self.assertEqual(ours(entries)[0]["matcher"], "startup|clear|compact")
        self.assertIn("self-test passed", result.stdout)

    def test_install_is_idempotent(self):
        run_install(self.cfg)
        result = run_install(self.cfg)
        self.assertEqual(len(ours(settings(self.cfg)["hooks"]["SessionStart"])), 1)
        self.assertIn("already registered", result.stdout)

    def test_keeps_other_hooks(self):
        original = json.dumps({"theme": "dark", "hooks": {"SessionStart": [GM_ENTRY]}}, indent=2)
        (self.cfg / "settings.json").write_text(original, encoding="utf-8")
        run_install(self.cfg)
        data = settings(self.cfg)
        self.assertEqual(data["theme"], "dark")
        self.assertIn(GM_ENTRY, data["hooks"]["SessionStart"])
        self.assertEqual(len(ours(data["hooks"]["SessionStart"])), 1)
        backup = self.cfg / "settings.json.overall-project.bak"
        self.assertEqual(backup.read_text(encoding="utf-8"), original)

    def test_uninstall(self):
        (self.cfg / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [GM_ENTRY]}}),
                                                encoding="utf-8")
        run_install(self.cfg)
        result = run_install(self.cfg, "--uninstall")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(settings(self.cfg)["hooks"]["SessionStart"], [GM_ENTRY])
        self.assertFalse((self.cfg / "skills" / "overall-project").exists())
        self.assertTrue((SKILL / "scripts" / "op.py").exists())

    def test_invalid_settings_untouched(self):
        (self.cfg / "settings.json").write_text("{not json", encoding="utf-8")
        result = run_install(self.cfg)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.cfg / "settings.json").read_text(encoding="utf-8"), "{not json")

    def test_status(self):
        run_install(self.cfg)
        self.assertIn("SessionStart on", run_install(self.cfg, "--status").stdout)


if __name__ == "__main__":
    unittest.main()
