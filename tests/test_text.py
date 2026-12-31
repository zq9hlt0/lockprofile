import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from lockprofile.cli import main
from lockprofile.text import _package

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ARGS = [
    str(EXAMPLES / "before.toml"),
    str(EXAMPLES / "after.toml"),
    "--environment",
    str(EXAMPLES / "linux311.json"),
    "--format",
    "text",
]


def run(args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(args)
    return code, out.getvalue()


class TextFormat(unittest.TestCase):
    def test_summary_names_the_profile_and_versions(self):
        code, text = run(ARGS)
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("CHANGED_OR_INVALID_PROFILE\n"))
        self.assertIn("selection differs: 2 profiles, e.g. extra color", text)
        self.assertIn("1 package changed across profiles:", text)
        self.assertIn("default install: same selection", text)
        self.assertLess(len(text.splitlines()), 10)

    def test_identical_locks(self):
        code, text = run([ARGS[0], ARGS[0], *ARGS[2:]])
        self.assertEqual(code, 0)
        self.assertNotIn("changed", text)

    def test_neither_lock_applies(self):
        lock = 'lock-version = "1.0"\ncreated-by = "t"\nrequires-python = "<3"\npackages = []\n'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "pylock.toml")
            path.write_text(lock)
            _, text = run([str(path), str(path), *ARGS[2:]])
        self.assertTrue(text.startswith("NO_COMMON_PERMITTED_PROFILE\n"), text)
        self.assertIn("default install: neither lock applies to this environment", text)
        self.assertNotIn("same selection", text)

    def test_several_targets(self):
        code, text = run(ARGS + ["--environment", ARGS[3]])
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("CHANGED_OR_INVALID_TARGET\n"))
        self.assertIn("\ntarget 1\n", text)

    def test_control_characters_from_a_lock_are_escaped(self):
        text = _package("a\x1b[2J", [{"version": "1\n"}], [])
        self.assertEqual(text, "a\\x1b[2J 1\\n -> absent")
