"""Checks for the Rex configuration (odd/tasks/rex-limits.md).

Run: python3 -m unittest tests/rex_test.py
Live checks need the rex CLI and a running Rex server; they skip otherwise.
"""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REX = ROOT / "rex"
HAS_REX = shutil.which("rex") is not None


def ghostty_theme(path):
    """Parse a Ghostty-format theme file into {key: value} and a palette list."""
    keys, palette = {}, {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if key == "palette":
            index, color = value.split("=")
            palette[int(index)] = color
        else:
            keys[key] = value
    return keys, [palette[i] for i in sorted(palette)]


class ThemeTest(unittest.TestCase):
    """T1: the Rex theme reproduces the Herdr RefactorIA palette."""

    def test_theme_matches_herdr_palette(self):
        herdr = json.loads((ROOT / "herdr/desktop/themes/refactoria.json").read_text())
        keys, palette = ghostty_theme(REX / "themes/refactoria")
        self.assertEqual(keys["background"], herdr["background"])
        self.assertEqual(keys["foreground"], herdr["foreground"])
        self.assertEqual(keys["cursor-color"], herdr["cursor"])
        self.assertEqual(keys["selection-background"], herdr["selection"])
        self.assertEqual(palette, herdr["ansi"])

    def test_appearance_script_is_valid_bash(self):
        result = subprocess.run(["bash", "-n", str(REX / "appearance.sh")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_init_lua_is_linked_by_installer(self):
        self.assertIn('"rex/init.lua|$HOME/.config/rex/init.lua|all"', (ROOT / "install.sh").read_text())


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveConfigTest(unittest.TestCase):
    """T1: init.lua loads in the running Rex server without errors."""

    def test_config_check_loads_repo_init_lua(self):
        result = subprocess.run(
            ["rex", "config", "check"],
            capture_output=True, text=True, env={**os.environ, "REX_CONFIG": str(REX / "init.lua")},
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
