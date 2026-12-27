import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "libraries/blender/skills/blender-to-unreal/scripts/check_inventory.py"
)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.manifest = self.root / "inventory.json"
        self.package = self.root / "Assets/Mesh.bin"
        self.package.parent.mkdir(parents=True)
        self.package.write_bytes(b"\xff\x00")
        self.source = self.root / "source.json"
        self.output = self.root / "output.json"
        self.source.write_text('{"a":[true,1],"b":null}', encoding="utf-8")
        self.output.write_text('{"b":null,"a":[true,1.0]}', encoding="utf-8")
        self.data = {
            "files": ["Assets/Mesh.bin"],
            "json_pairs": [["source.json", "output.json"]],
        }

    def snapshot(self):
        return {
            path: (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
            for path in self.root.rglob("*")
        }

    def check(self, *, success=False, raw=None):
        self.manifest.write_text(json.dumps(self.data) if raw is None else raw, encoding="utf-8")
        before = self.snapshot()
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), "--root", str(self.root),
             "--manifest", str(self.manifest)],
            cwd=self.root, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if not success:
            self.assertTrue(result.stderr)

    def test_success(self):
        self.check(success=True)
        del self.data["json_pairs"]
        self.check(success=True)

    def test_wrong_case_and_unsafe_paths(self):
        for name in (
            "assets/Mesh.bin", "Assets/mesh.bin", "Assets/../source.json",
            "../project/source.json", str(self.source), "/source.json",
            "C:/source.json", "Assets\\Mesh.bin", "./source.json", "Assets//Mesh.bin",
        ):
            with self.subTest(name=name):
                self.data["files"] = [name]
                self.check()
                self.data["files"] = ["Assets/Mesh.bin"]
                self.data["json_pairs"] = [[name, "source.json"]]
                self.check()

    def test_missing_empty_or_directory(self):
        self.package.write_bytes(b"")
        self.check()
        self.package.unlink()
        self.check()
        self.package.mkdir()
        self.check()

    def test_invalid_manifest(self):
        for raw in (
            "{", "[]", "{}", '{"files":[]}', '{"files":[null]}',
            '{"files":["source.json","source.json"]}',
            '{"files":["source.json"],"files":["output.json"]}',
            '{"files":["source.json"],"json_pairs":[["source.json"]]}',
        ):
            with self.subTest(raw=raw):
                self.check(raw=raw)

    def test_invalid_or_different_json(self):
        for raw in (
            "{", '{"a":1,"a":1}', "NaN", "Infinity", "-Infinity",
            '{"a":[1,1],"b":null}', '{"a":[true,1.00000000000000001],"b":null}',
            '{"a":[1,true],"b":null}', '{"a":[true,1]}',
        ):
            with self.subTest(raw=raw):
                self.output.write_text(raw, encoding="utf-8")
                self.check()

    def test_linked_file_and_directory(self):
        try:
            (self.root / "alias").symlink_to(self.source)
            (self.root / "linked").symlink_to(self.package.parent, target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"Symlinks unavailable: {error}")
        for name in ("alias", "linked/Mesh.bin"):
            self.data["files"] = [name]
            self.check()
