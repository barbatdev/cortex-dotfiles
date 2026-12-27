"""Exercise Herdr home asset installation without launching the macOS app.

Run with: python3 tests/herdr_sync_test.py (requires zsh).
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "herdr/desktop"
HELPERS = ROOT / "zsh/scripts/profile-helpers.zsh"


class HerdrSyncTests(unittest.TestCase):
    def test_sync_copies_images_and_helpers_but_links_entrypoints(self):
        images = sorted(DESKTOP.glob("mods/refactoria-tabs/*.svg"))
        images += sorted(DESKTOP.glob("mods/refactoria-chrome/*.png"))
        self.assertIn(DESKTOP / "mods/refactoria-tabs/github.svg", images)
        self.assertIn(DESKTOP / "mods/refactoria-chrome/logo.png", images)
        self.assertIn(DESKTOP / "mods/refactoria-chrome/wordmark.png", images)
        copied = images + sorted(DESKTOP.glob("mods/refactoria-*/icons/*.svg"))
        copied += [p for p in DESKTOP.glob("mods/refactoria-*/*.js")
                   if p.name != "main.js"]
        linked = [DESKTOP / name for name in
                  ("themes/refactoria.json", "layouts/refactoria.json", "keys.json")]
        linked += sorted(DESKTOP.glob("mods/refactoria-*/main.js"))
        linked += sorted(DESKTOP.glob("mods/refactoria-*/mod.json"))
        original = {p: p.read_bytes() for p in copied}

        with tempfile.TemporaryDirectory(prefix="herdr-sync-") as directory:
            home = Path(directory)
            homes = [home / ".config" / name for name in
                     ("herdr-app", "herdr-app-2", "herdr-app-3")]
            for target in homes:
                target.mkdir(parents=True)
            environment = dict(os.environ, HOME=str(home))
            command = 'source "$1"; _DOTFILES_DIR="$2"; herdr-sync'

            def sync():
                result = subprocess.run(
                    ["zsh", "-dfc", command, "test", str(HELPERS), str(ROOT)],
                    env=environment, text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout, "".join(
                    f"herdr-sync: {target.name} synced\n" for target in homes))

            def assert_installed():
                for target in homes:
                    for source in copied:
                        destination = target / source.relative_to(DESKTOP)
                        with self.subTest(home=target.name, asset=str(source)):
                            self.assertTrue(destination.is_file(), str(destination))
                            self.assertFalse(destination.is_symlink(), str(destination))
                            self.assertEqual(destination.read_bytes(), original[source])
                    for source in linked:
                        destination = target / source.relative_to(DESKTOP)
                        self.assertTrue(destination.is_symlink(), str(destination))
                        self.assertEqual(destination.resolve(), source)

            sync()
            assert_installed()
            # Existing homes must refresh stale files and replace symlinked assets
            # without writing through those links into the repository.
            for target in homes:
                for index, source in enumerate(copied):
                    destination = target / source.relative_to(DESKTOP)
                    if index % 2:
                        destination.unlink()
                        destination.symlink_to(source)
                    else:
                        destination.write_bytes(b"stale asset")
            sync()
            assert_installed()
            self.assertEqual({p: p.read_bytes() for p in copied}, original)
            sync()
            assert_installed()


if __name__ == "__main__":
    unittest.main()
