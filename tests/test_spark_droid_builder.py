import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_spark_droid_android.py"
SPEC = importlib.util.spec_from_file_location("spark_builder", SCRIPT)
builder = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(builder)


class ResolveInputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def touch(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")

    def test_single_nup_needs_no_keys(self):
        nup = self.root / "owned-game.nup"
        self.touch(nup)
        self.assertEqual(builder.resolve_input(nup, None), (nup, "nup"))

    def test_folder_with_one_nup_needs_no_keys(self):
        folder = self.root / "nup-folder"
        self.touch(folder / "owned-game.nup")
        self.assertEqual(builder.resolve_input(folder, None), (folder, "nup"))

    def test_single_nsp_resolves_to_parent_and_requires_keys(self):
        folder = self.root / "packages"
        nsp = folder / "base.nsp"
        self.touch(nsp)
        keys = self.root / "prod.keys"
        self.touch(keys)
        self.assertEqual(builder.resolve_input(nsp, keys), (folder, "packages"))

    def test_xci_folder_requires_keys(self):
        folder = self.root / "packages"
        self.touch(folder / "cartridge.xci")
        keys = self.root / "prod.keys"
        self.touch(keys)
        self.assertEqual(builder.resolve_input(folder, keys), (folder, "packages"))

    def test_nsp_folder_without_keys_is_rejected(self):
        folder = self.root / "packages"
        self.touch(folder / "base.nsp")
        with self.assertRaisesRegex(ValueError, "prod.keys"):
            builder.resolve_input(folder, None)

    def test_mixed_nup_and_nsp_is_rejected(self):
        folder = self.root / "mixed"
        self.touch(folder / "container.nup")
        self.touch(folder / "base.nsp")
        keys = self.root / "prod.keys"
        self.touch(keys)
        with self.assertRaisesRegex(ValueError, "No mezcles NUP"):
            builder.resolve_input(folder, keys)

    def test_dump_folder_is_passed_to_upstream_scanner(self):
        folder = self.root / "dump"
        (folder / builder.TITLE_ID / "extracted").mkdir(parents=True)
        self.assertEqual(builder.resolve_input(folder, None), (folder, "dump"))

    def test_unrecognized_file_is_rejected(self):
        file = self.root / "readme.txt"
        self.touch(file)
        with self.assertRaisesRegex(ValueError, "Formato individual"):
            builder.resolve_input(file, None)


if __name__ == "__main__":
    unittest.main()
