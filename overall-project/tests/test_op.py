import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import op  # noqa: E402

OP = str(SCRIPTS / "op.py")


def run_op(args, stdin="", cwd=None, env=None):
    return subprocess.run([sys.executable, OP, *args], input=stdin, capture_output=True,
                          text=True, encoding="utf-8", cwd=cwd, env=env, timeout=30)


SUMMARY = "# Project overview: X\n## Active work\n- [a] doing\n"
DETAILS = "<!-- DETAILS: below this line is read on demand -->\n## Log\nSECRET-DETAIL\n"


class FindRoot(unittest.TestCase):
    def test_find_root_walks_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "proj" / "a" / "b").mkdir(parents=True)
            (tmp / "proj" / op.FILENAME).write_text("x", encoding="utf-8")
            self.assertEqual(op.find_root(tmp / "proj" / "a" / "b", home=tmp), tmp / "proj")

    def test_find_root_ignores_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "x").mkdir()
            (tmp / op.FILENAME).write_text("x", encoding="utf-8")
            self.assertIsNone(op.find_root(tmp / "x", home=tmp))


class Split(unittest.TestCase):
    def test_split_with_marker(self):
        self.assertEqual(op.split_summary("A\n<!-- DETAILS: below -->\nB"), ("A\n", True))

    def test_split_without_marker(self):
        self.assertEqual(op.split_summary("A\nB"), ("A\nB", False))


class Cap(unittest.TestCase):
    def test_cap_cuts_at_line(self):
        text = ("x" * 99 + "\n") * 30
        out, cut = op.cap_summary(text, 2000)
        self.assertTrue(cut)
        self.assertLessEqual(len(out), 2000)
        self.assertTrue(out.endswith("\n"))

    def test_cap_long_single_line(self):
        out, cut = op.cap_summary("y" * 5000, 2000)
        self.assertTrue(cut)
        self.assertEqual(len(out), 2000)

    def test_summary_cap_value(self):
        self.assertEqual(op.SUMMARY_CAP, 6000)

    def test_cap_short_untouched(self):
        self.assertEqual(op.cap_summary("short\n", 2000), ("short\n", False))


class Read(unittest.TestCase):
    def test_read_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / op.FILENAME
            path.write_bytes(b"\xef\xbb\xbf# T\n\xff")
            self.assertTrue(op.read_overview(path).startswith("# T"))


class SessionStart(unittest.TestCase):
    def test_session_start_silent_without_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_op(["session-start"], json.dumps({"cwd": tmp}))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_session_start_silent_on_garbage_stdin(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_op(["session-start"], "not json", cwd=tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def _project(self, tmp, summary=SUMMARY):
        (Path(tmp) / op.FILENAME).write_text(summary + DETAILS, encoding="utf-8")

    def test_session_start_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._project(tmp)
            result = run_op(["session-start"], json.dumps({"cwd": tmp}))
            self.assertEqual(result.returncode, 0)
            out = json.loads(result.stdout)["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "SessionStart")
            context = out["additionalContext"]
            self.assertIn("[a] doing", context)
            self.assertIn("PROJECT-OVERVIEW.md", context)
            self.assertNotIn("SECRET-DETAIL", context)

    def test_session_start_non_ascii_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "Dự án Đặng"
            project.mkdir()
            self._project(project)
            payload = json.dumps({"cwd": str(project)}, ensure_ascii=False).encode("utf-8")
            result = subprocess.run([sys.executable, OP, "session-start"], input=payload,
                                    capture_output=True, timeout=30,
                                    env={**__import__("os").environ, "PYTHONUTF8": "0"})
            context = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("[a] doing", context)

    def test_session_start_cwd_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._project(tmp)
            result = run_op(["session-start"], "", cwd=tmp)
            self.assertIn("[a] doing", json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_session_start_truncation_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._project(tmp, SUMMARY + ("z" * 79 + "\n") * 100)
            result = run_op(["session-start"], json.dumps({"cwd": tmp}))
            self.assertIn("summary truncated", json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_session_start_plain(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._project(tmp)
            result = run_op(["session-start", "--plain"], "", cwd=tmp)
            self.assertIn("[a] doing", result.stdout)
            with self.assertRaises(ValueError):
                json.loads(result.stdout)


if __name__ == "__main__":
    unittest.main()
