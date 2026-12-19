"""Regression tests for the reader guide indexes."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_docs


class GuideIndex(unittest.TestCase):
    def check(self, index, guide, name="PLAYBOOK.md"):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "docs").mkdir()
            (root / "docs/audit.md").write_text(guide, encoding="utf-8")
            contents = f"## {check_docs.GUIDE_INDEXES[name]}\n\n{index}"
            (root / name).write_text(contents, encoding="utf-8")
            output = StringIO()
            with patch.object(check_docs, "ROOT", root), redirect_stdout(output):
                failed = check_docs.check()
            return failed, output.getvalue()

    def test_prose_link_does_not_replace_a_missing_entry(self):
        index = """[See the trace](docs/audit.md#trace-a-read)
* <a id="audit"></a>[Audit evidence](docs/audit.md)
"""
        for name in ("ARCHITECTURE.md", "IMPLEMENTERS-GUIDE.md", "PLAYBOOK.md"):
            with self.subTest(name=name):
                failed, output = self.check(index, "# Audit\n## Trace a read\n", name)
                self.assertTrue(failed)
                expected = f"{name}: missing index entry for docs/audit.md#trace-a-read"
                self.assertIn(expected, output)

    def test_other_lists_are_outside_the_index(self):
        failed, output = self.check("## Related tasks\n* [Audit](docs/audit.md)",
                                    "# Audit\n## Trace a read")
        self.assertFalse(failed, output)

    def test_page_link_covers_only_the_first_title(self):
        failed, output = self.check("* [Audit](docs/audit.md)", "# Audit\n# Risk signals")
        self.assertTrue(failed)
        self.assertIn("missing index entry for docs/audit.md#risk-signals", output)
        self.assertNotIn("audit.md#audit", output)

    def test_short_labels_and_optional_detail(self):
        index = """* [Audit](docs/audit.md)
  * <a id="legacy"></a>[Duration](docs/audit.md#how-long-can-access-continue)
"""
        guide = """# Audit
## How long can access continue?
### Example
```sh
# A shell comment
```
~~~
## Sample output
~~~
"""
        failed, output = self.check(index, guide)
        self.assertFalse(failed, output)

    def test_ordinary_link_check_still_catches_stale_targets(self):
        failed, output = self.check("* [Audit](docs/audit.md#gone)", "# Audit")
        self.assertTrue(failed)
        self.assertIn("unresolved docs/audit.md#gone", output)


if __name__ == "__main__":
    unittest.main()
