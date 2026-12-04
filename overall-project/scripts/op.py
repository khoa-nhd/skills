#!/usr/bin/env python3
"""overall-project: give every new Claude Code session the project's overview.

  session-start [--plain]   SessionStart hook: inject the summary part of
                            PROJECT-OVERVIEW.md (JSON; --plain prints text)
  status                    where the file is, summary size, staleness, hook state

Silent, exit 0, in folders without PROJECT-OVERVIEW.md and on any error, so it
never gets in the way of starting a session.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

FILENAME = "PROJECT-OVERVIEW.md"
MARKER = "<!-- DETAILS"
SUMMARY_CAP = 6000  # about 1,500 tokens per session; Claude Code keeps hook context under 10,000 chars
SKILL_DIR = Path(__file__).resolve().parent.parent
OUR_HOOK = re.compile(r"[\\/]op\.py\b")

INSTRUCTION = (
    "Details are below the DETAILS marker in that file: features in depth, architecture, data model, "
    "key flows, module map, setup, testing, release, known issues, glossary, decisions, open questions, log. "
    "Read the sections your task touches before exploring the code.\n"
    "Keep the file current: after finishing a task or milestone, after the user confirms a decision, "
    "after a commit, and before ending a reply where work stops mid-task. Re-read the file right before "
    "editing; edit only your own Active work line (match an existing [slug] or add one); update Progress, "
    "Decisions, Log and the Last updated date with targeted edits; if an edit fails because the file "
    "changed, re-read and retry. Never write secrets. Full procedure: {save_md}"
)


def find_root(start: Path, home: Path | None = None) -> Path | None:
    """The nearest folder at or above `start` holding FILENAME, stopping below `home`."""
    home = (home or Path.home()).resolve()
    folder = start.resolve()
    while folder != home:
        if (folder / FILENAME).is_file():
            return folder
        if folder.parent == folder:
            return None
        folder = folder.parent
    return None


def read_overview(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def split_summary(text: str) -> tuple[str, bool]:
    """Text above the first DETAILS marker line, and whether there was one."""
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.strip().startswith(MARKER):
            return "".join(lines[:index]), True
    return text, False


def cap_summary(summary: str, cap: int = SUMMARY_CAP) -> tuple[str, bool]:
    if len(summary) <= cap:
        return summary, False
    cut = summary.rfind("\n", 0, cap)
    return (summary[:cut + 1] if cut >= 0 else summary[:cap]), True


def build_context(root: Path, header: str = "") -> str:
    path = root / FILENAME
    summary, _marker = split_summary(read_overview(path))
    summary, was_cut = cap_summary(summary)
    parts = [f"Project overview: {path.as_posix()}{header}", "", summary.rstrip("\n")]
    if was_cut:
        parts.append(f"[summary truncated at {SUMMARY_CAP} chars — open the file for the rest]")
    parts += ["", INSTRUCTION.format(save_md=(SKILL_DIR / "references" / "save.md").as_posix())]
    return "\n".join(parts)


def read_stdin(timeout: float = 2.0) -> str:
    """Hook input, without ever hanging when no one writes or closes stdin."""
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    chunks: list[bytes] = []

    def reader() -> None:
        # Raw bytes decoded as UTF-8: Claude Code sends UTF-8, while sys.stdin would use
        # the locale code page (cp1252 on many Windows machines) and garble non-ASCII paths.
        # os.read, not sys.stdin.buffer: a daemon thread inside the buffered reader at exit
        # can abort the interpreter during shutdown.
        try:
            descriptor = sys.stdin.fileno()
            while True:
                block = os.read(descriptor, 65536)
                if not block:
                    break
                chunks.append(block)
        except (OSError, ValueError, AttributeError):
            pass

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    thread.join(timeout)
    return b"".join(chunks).decode("utf-8-sig", "replace")


def hook_cwd() -> Path:
    try:
        data = json.loads(read_stdin() or "null")
    except ValueError:
        data = None
    if isinstance(data, dict) and isinstance(data.get("cwd"), str) and data["cwd"]:
        return Path(data["cwd"])
    return Path(os.getcwd())


@dataclass
class Staleness:
    days: int
    commits: int | None  # None: no git, no commits, or the file is not committed
    stale: bool


def git_out(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def staleness(root: Path, file: Path, now: float | None = None) -> Staleness:
    now = time.time() if now is None else now
    days = max(0, int((now - file.stat().st_mtime) // 86400))
    commits = None
    last = git_out(root, "log", "-1", "--format=%H", "--", file.name)
    if last:
        if git_out(root, "status", "--porcelain", "--", file.name):
            # Saved but not committed yet: only commits made after that save count.
            count = git_out(root, "rev-list", "--count", f"--since=@{int(file.stat().st_mtime) + 1}", "HEAD")
        else:
            count = git_out(root, "rev-list", "--count", f"{last}..HEAD")
        if count and count.isdigit():
            commits = int(count)
    stale = commits is not None and (commits >= 10 or (days >= 7 and commits > 0))
    return Staleness(days, commits, stale)


def plural(count: int, word: str) -> str:
    return f"{count} {word}" + ("" if count == 1 else "s")


def header_for(s: Staleness) -> str:
    header = f" — updated {plural(s.days, 'day')} ago"
    if s.commits is not None:
        header += f", {plural(s.commits, 'commit')} since"
    if s.stale:
        header += " — may be stale: verify against the code before relying on Active work and Progress"
    return header


def header_for_root(root: Path) -> str:
    try:
        return header_for(staleness(root, root / FILENAME))
    except OSError:
        return ""


def hook_registered() -> bool:
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude"))
    try:
        data = json.loads((config / "settings.json").read_text(encoding="utf-8"))
        entries = data["hooks"]["SessionStart"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    for entry in entries if isinstance(entries, list) else []:
        for hook in (entry.get("hooks") or []) if isinstance(entry, dict) else []:
            command = hook.get("command", "") if isinstance(hook, dict) else ""
            if OUR_HOOK.search(command) and "session-start" in command:
                return True
    return False


def cmd_status() -> int:
    cwd = Path(os.getcwd())
    root = find_root(cwd)
    if root is None:
        print(f"no {FILENAME} found from {cwd.as_posix()} — run /overall-project init to create one")
    else:
        path = root / FILENAME
        summary, marker = split_summary(read_overview(path))
        over = " OVER CAP" if len(summary) > SUMMARY_CAP else ""
        print(f"file: {path.as_posix()}")
        print(f"summary: {len(summary)}/{SUMMARY_CAP} chars{over}")
        print(f"details marker: {'yes' if marker else 'no (whole file counts as summary)'}")
        print("freshness:" + header_for_root(root).replace(" — ", " ", 1))
    print(f"hook: {'on' if hook_registered() else 'off'}")
    return 0


def cmd_session_start(plain: bool) -> int:
    try:
        root = find_root(hook_cwd())
        if root is None:
            return 0
        context = build_context(root, header_for_root(root))
        if plain:
            print(context)
        else:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": context}}, ensure_ascii=False))
    except Exception:  # never break session start
        return 0
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    args = list(sys.argv[1:] if argv is None else argv)
    command = args[0] if args else ""
    if command == "session-start":
        return cmd_session_start("--plain" in args[1:])
    if command == "status":
        return cmd_status()
    print(__doc__.strip())
    return 0 if command in ("", "help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main())
