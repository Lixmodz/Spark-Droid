import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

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

    def test_offline_build_does_not_install_generic_launcher(self):
        command = builder.make_builder_command(
            Path("builder.py"), self.root / "owned.nup", "nup", None, None, None
        )
        self.assertIn("--no-push", command)
        self.assertNotIn("--serial", command)

    def test_serial_build_enables_android_assisted_decode_without_no_push(self):
        command = builder.make_builder_command(
            Path("builder.py"), self.root / "owned.nup", "nup", None, None, "DEVICE123"
        )
        self.assertEqual(command[command.index("--serial") + 1], "DEVICE123")
        self.assertNotIn("--no-push", command)

    def test_data_zip_has_manifest_and_real_newline_defaults(self):
        work = self.root / "build"
        game = work / "extract" / builder.PACKAGE_VERSION
        (game / "RomFS.img").parent.mkdir(parents=True)
        self.touch(game / "RomFS.img")
        self.touch(game / "control.nacp")
        code = work / ("patched_android_" + builder.PACKAGE_VERSION)
        self.touch(code / "main.fixups.tsv")
        self.touch(work / "font" / "standard.ttf")
        output = self.root / "prepared.zip"
        builder.make_data_package(work, output)
        with zipfile.ZipFile(output) as archive:
            self.assertIn("spark-droid-package.json", archive.namelist())
            self.assertIn("code/main.fixups.tsv", archive.namelist())
            self.assertEqual(archive.read("defaults.txt"), b"DM_LANG=en-US\n")


if __name__ == "__main__":
    unittest.main()
