import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import op  # noqa: E402

TEMPLATE = SKILL / "assets" / "overview-template.md"


class Docs(unittest.TestCase):
    def test_template_has_marker_and_fits_cap(self):
        summary, marker = op.split_summary(TEMPLATE.read_text(encoding="utf-8"))
        self.assertTrue(marker)
        self.assertLessEqual(len(summary), op.SUMMARY_CAP)

    def test_template_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        summary, _ = op.split_summary(text)
        details = text[len(summary):]
        for heading in ("## What it is", "## Stack and commands", "## Rules", "## Active work", "## Progress"):
            self.assertIn(heading, summary)
        for heading in ("## Architecture", "## Decisions", "## Open questions", "## Log"):
            self.assertIn(heading, details)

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
