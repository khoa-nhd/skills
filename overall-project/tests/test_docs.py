import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import op  # noqa: E402

TEMPLATE = SKILL / "assets" / "overview-template.md"
SUMMARY_SECTIONS = ("## What it is", "## Main features", "## Stack and commands", "## Project layout",
                    "## How it works", "## Rules", "## Active work", "## Progress")
DETAIL_SECTIONS = ("## Features in depth", "## Architecture", "## Data model and storage", "## Key flows",
                   "## Module map", "## Setup and environment", "## Testing", "## Release and deploy",
                   "## Known issues and tech debt", "## Glossary", "## Decisions", "## Open questions", "## Log")


class Docs(unittest.TestCase):
    def test_template_has_marker_and_fits_cap(self):
        summary, marker = op.split_summary(TEMPLATE.read_text(encoding="utf-8"))
        self.assertTrue(marker)
        self.assertLessEqual(len(summary), op.SUMMARY_CAP)

    def test_template_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        summary, _ = op.split_summary(text)
        details = text[len(summary):]
        for heading in SUMMARY_SECTIONS:
            self.assertIn(heading, summary)
        for heading in DETAIL_SECTIONS:
            self.assertIn(heading, details)

    def test_template_summary_leaves_room(self):
        summary, _ = op.split_summary(TEMPLATE.read_text(encoding="utf-8"))
        self.assertLessEqual(len(summary), 1500)  # placeholders must leave most of the cap for content

    def test_build_md_covers_init_and_refresh(self):
        text = (SKILL / "references" / "build.md").read_text(encoding="utf-8")
        for word in ("init", "refresh", "subagent", "Active work", "Decisions", "Log"):
            self.assertIn(word, text)

    def test_skill_lists_refresh(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("refresh", text)
        self.assertIn("references/build.md", text)

    def test_docs_state_current_cap(self):
        for name in ("SKILL.md", "README.md", "references/save.md", "assets/overview-template.md"):
            text = (SKILL / name).read_text(encoding="utf-8")
            self.assertIn("6000", text, name)
            self.assertNotIn("2000", text, name)

    def test_save_md_exists_where_hook_points(self):
        save_md = op.SKILL_DIR / "references" / "save.md"
        self.assertTrue(save_md.is_file())
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / op.FILENAME).write_text("# T\n", encoding="utf-8")
            self.assertIn(save_md.as_posix(), op.build_context(Path(tmp)))

    def test_skill_frontmatter(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---"))
        self.assertIn("name: overall-project", text)
        self.assertIn("description:", text)

    def test_root_readme_lists_skill(self):
        self.assertIn("[overall-project](overall-project/)", (SKILL.parent / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
