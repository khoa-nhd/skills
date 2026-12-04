import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import op  # noqa: E402

OP = str(SCRIPTS / "op.py")
HAS_GIT = shutil.which("git") is not None


def git(root, *args):
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false", *args],
                   cwd=root, check=True, capture_output=True)


def empty_commits(root, count):
    for index in range(count):
        git(root, "commit", "--allow-empty", "-q", "-m", f"c{index}")


def write_overview(root, text="# Project overview: X\n- [a] doing\n"):
    path = Path(root) / op.FILENAME
    path.write_text(text, encoding="utf-8")
    return path


def committed_project(root, after):
    git(root, "init", "-q")
    path = write_overview(root)
    git(root, "add", op.FILENAME)
    git(root, "commit", "-q", "-m", "overview")
    empty_commits(root, after)
    return path


class Staleness(unittest.TestCase):
    def test_no_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_overview(tmp)
            s = op.staleness(Path(tmp), path)
            self.assertIsNone(s.commits)
            self.assertFalse(s.stale)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_repo_no_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp, "init", "-q")
            path = write_overview(tmp)
            self.assertIsNone(op.staleness(Path(tmp), path).commits)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_untracked_in_repo_with_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp, "init", "-q")
            (Path(tmp) / "other.txt").write_text("o", encoding="utf-8")
            git(tmp, "add", "other.txt")
            git(tmp, "commit", "-q", "-m", "other")
            path = write_overview(tmp)
            self.assertIsNone(op.staleness(Path(tmp), path).commits)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_commits_since(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = committed_project(tmp, 3)
            s = op.staleness(Path(tmp), path)
            self.assertEqual(s.commits, 3)
            self.assertFalse(s.stale)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_stale_by_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = committed_project(tmp, 10)
            self.assertTrue(op.staleness(Path(tmp), path).stale)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_stale_by_age(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = committed_project(tmp, 1)
            s = op.staleness(Path(tmp), path, now=path.stat().st_mtime + 8 * 86400)
            self.assertEqual(s.days, 8)
            self.assertTrue(s.stale)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_uncommitted_save_not_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = committed_project(tmp, 0)
            for index in range(10):
                (Path(tmp) / f"f{index}.txt").write_text("x", encoding="utf-8")
                git(tmp, "add", f"f{index}.txt")
                git(tmp, "commit", "-q", "-m", f"code {index}")
            os.utime(path, (path.stat().st_atime, path.stat().st_mtime + 5))
            path.write_text(path.read_text(encoding="utf-8") + "- [b] new\n", encoding="utf-8")
            s = op.staleness(Path(tmp), path)
            self.assertEqual(s.commits, 0)
            self.assertFalse(s.stale)

    def test_header_text(self):
        header = op.header_for(op.Staleness(8, 1, True))
        self.assertIn("8 days ago", header)
        self.assertIn("1 commit since", header)
        self.assertIn("may be stale", header)

    def test_header_without_commits(self):
        header = op.header_for(op.Staleness(1, None, False))
        self.assertIn("1 day ago", header)
        self.assertNotIn("commit", header)
        self.assertNotIn("stale", header)


class Status(unittest.TestCase):
    def test_status_reports_over_cap(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cfg:
            write_overview(tmp, "# T\n" + ("w" * 99 + "\n") * 25)
            env = {**os.environ, "CLAUDE_CONFIG_DIR": cfg}
            result = subprocess.run([sys.executable, OP, "status"], cwd=tmp, env=env, capture_output=True,
                                    text=True, encoding="utf-8", timeout=30)
            self.assertEqual(result.returncode, 0)
            self.assertIn("OVER CAP", result.stdout)
            self.assertIn("hook: off", result.stdout)

    def test_status_without_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, OP, "status"], cwd=tmp, capture_output=True,
                                    text=True, encoding="utf-8", timeout=30)
            self.assertEqual(result.returncode, 0)
            self.assertIn("no PROJECT-OVERVIEW.md found", result.stdout)

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_session_start_includes_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            committed_project(tmp, 10)
            result = subprocess.run([sys.executable, OP, "session-start"], input=json.dumps({"cwd": tmp}),
                                    capture_output=True, text=True, encoding="utf-8", timeout=30)
            context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("may be stale", context)


if __name__ == "__main__":
    unittest.main()
