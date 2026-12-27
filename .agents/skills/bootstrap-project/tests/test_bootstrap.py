import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bootstrap.py"
CORE = {"code-reviewer", "verify-change", "handoff", "maintain-planning",
        "coordinate-development"}
GAME = {"prototype-stage", "review-gameplay", "optimize-performance"}
UNITY = {"unity-development", "verify-gameplay", "unity-profiling"}
UNREAL = {"unreal-content", "unreal-gameplay"}
BLENDER = {"blender-authoring", "blender-to-unreal"}
INVENTORY = Path("blender-to-unreal/scripts/check_inventory.py")
SUPPORT = {
    "dashboard/desk.py": "print('desk')\n",
    "dashboard/app.js": "const ready = true;\n",
    "dashboard/brand.svg": '<svg xmlns="http://www.w3.org/2000/svg"/>\n',
    "dashboard/index.html": "<!doctype html><title>Desk</title>\n",
    "dashboard/style.css": "body { color: navy; }\n",
    "dashboard/README.md": "# Dashboard\n",
    "references/reporting.md": "# Reporting\n",
}


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.library = self.root / "library"
        self.target = self.root / "project"
        self.target.mkdir()
        templates = self.library / "templates"
        templates.mkdir(parents=True)
        (templates / "AGENTS.project.md").write_text(
            "# Project\n\n## Work in this repository\n\nWork locally.\n\n"
            "## Change and delivery checks\n\nUse Conventional Commits.\n\n"
            "## Optional integration agreement\n\nOPTIONAL_INTEGRATION_MARKER\n",
            encoding="utf-8")
        (templates / "AGENTS.unity.md").write_text(
            "# Unity\n\n## Protect assets and player data\n\nProtect assets.\n\n"
            "## Work safely\n\nUse Unity conventions.\n", encoding="utf-8")
        (templates / "AGENTS.unreal.md").write_text(
            "# Unreal\n\n## Protect Unreal packages\n\nSave only affected packages.\n\n"
            "## Verify Unreal changes\n\nCheck the editor log.\n", encoding="utf-8")
        (templates / "AGENTS.blender.md").write_text(
            "# Blender\n\n## Protect Blender sources\n\nPreserve editable files.\n",
            encoding="utf-8")
        sources = {
            ".agents/skills": CORE | {"integration"},
            "libraries/game-development/skills": GAME | {"design-puzzle"},
            "libraries/unity/skills": UNITY,
            "libraries/unreal/skills": UNREAL,
            "libraries/blender/skills": BLENDER,
        }
        for base, slugs in sources.items():
            for slug in slugs:
                folder = self.library / base / slug
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(
                    f"---\nname: {slug}\ndescription: Test {slug} skill.\n---\n\n# {slug}\n",
                    encoding="utf-8")
        inventory = self.library / "libraries/blender/skills" / INVENTORY
        inventory.parent.mkdir()
        inventory.write_text("print('inventory')\n", encoding="utf-8")
        for name, dependencies in {
            "integration": ["code-reviewer", "coordinate-development", "handoff", "verify-change"],
            "coordinate-development": ["handoff"],
        }.items():
            for dependency in dependencies:
                self.link(f".agents/skills/{name}", dependency)
        for relative, content in SUPPORT.items():
            path = self.library / ".agents/skills/integration" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def link(self, folder, dependency):
        with (self.library / folder / "SKILL.md").open("a", encoding="utf-8") as out:
            out.write(f"[Required](../{dependency}/SKILL.md)\n")

    def run_bootstrap(self, kind="software", *args, target=None):
        profile = ["--kind", kind] if kind else []
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--library", str(self.library),
             "--target", str(target or self.target), *profile, *args],
            text=True, capture_output=True, check=False)

    def snapshot(self):
        return {str(p.relative_to(self.root)): (
            ("link", os.readlink(p)) if p.is_symlink() else
            ("dir",) if p.is_dir() else ("file", p.read_bytes()))
            for p in self.root.rglob("*")}

    def installed(self):
        folder = self.target / ".agents/skills"
        return {p.name for p in folder.iterdir()} if folder.exists() else set()

    def test_dry_run_writes_nothing(self):
        before = self.snapshot()
        result = self.run_bootstrap("unity-game", "--include", "design-puzzle")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)
        result = self.run_bootstrap("software", "--include", "integration")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(".agents/skills/integration/dashboard/desk.py", result.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_targeted_install_resolves_once_and_preserves_instructions(self):
        before = self.snapshot()
        preview = self.run_bootstrap(None, "--only", "integration")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("integration -> coordinate-development -> handoff", preview.stdout)
        self.assertEqual(preview.stdout.splitlines().count("Add handoff"), 1)
        self.assertEqual(before, self.snapshot())
        flags = ("--only", "integration", "--only", "code-reviewer", "--apply")
        result = self.run_bootstrap(None, *flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), (CORE - {"maintain-planning"}) | {"integration"})
        self.assertFalse((self.target / "AGENTS.md").exists())
        before = self.snapshot()
        repeat = self.run_bootstrap(None, *flags)
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(before, self.snapshot())

    def test_cross_library_transitive_dependency_and_catalog(self):
        self.link("libraries/unity/skills/unity-development", "design-puzzle")
        self.link("libraries/game-development/skills/design-puzzle", "coordinate-development")
        result = self.run_bootstrap(None, "--only", "unity-development", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), {"unity-development", "design-puzzle",
                                            "coordinate-development", "handoff"})
        result = self.run_bootstrap("unity", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Keep design-puzzle", result.stdout)
        catalog = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(catalog.count("[$design-puzzle]"), 1)

    def test_dependency_errors_preflight_before_writing(self):
        for dependency in ("missing", "integration"):
            with self.subTest(dependency=dependency):
                source = self.library / ".agents/skills/handoff/SKILL.md"
                original = source.read_bytes()
                self.link(".agents/skills/handoff", dependency)
                before = self.snapshot()
                result = self.run_bootstrap(None, "--only", "integration", "--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"handoff -> {dependency}", result.stderr)
                self.assertEqual(before, self.snapshot())
                source.write_bytes(original)

    def test_local_dependency_edits_preserved(self):
        local = self.target / ".agents/skills/handoff/SKILL.md"
        local.parent.mkdir(parents=True)
        local.write_text("local changes", encoding="utf-8")
        before = self.snapshot()
        result = self.run_bootstrap(None, "--only", "integration", "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Existing skill differs", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_defaults_and_includes(self):
        cases = [
            ("software", (), CORE),
            ("game", (), CORE | GAME),
            ("unity", (), CORE | {"unity-development", "unity-profiling"}),
            ("unity-game", (), CORE | GAME | UNITY),
            ("unreal", (), CORE | {"unreal-content"}),
            ("unreal-game", (), CORE | GAME | UNREAL),
            ("blender", (), CORE | {"blender-authoring"}),
            ("software", ("--include", "blender-authoring"), CORE | {"blender-authoring"}),
            ("game", ("--include", "unreal-gameplay"), CORE | GAME | {"unreal-gameplay"}),
            ("unreal-game", ("--include", "blender-to-unreal"),
             CORE | GAME | UNREAL | {"blender-to-unreal"}),
            ("blender", ("--include", "blender-to-unreal"), CORE | BLENDER),
            ("software", ("--include", "integration"), CORE | {"integration"}),
            ("software", ("--include", "integration", "--exclude", "maintain-planning"),
             (CORE - {"maintain-planning"}) | {"integration"}),
            ("game", ("--include", "integration", "--include", "design-puzzle"),
             CORE | GAME | {"integration", "design-puzzle"}),
            ("game", ("--include", "design-puzzle"), CORE | GAME | {"design-puzzle"}),
        ]
        for index, (kind, flags, expected) in enumerate(cases):
            with self.subTest(kind=kind, flags=flags):
                target = self.root / f"project-{index}"
                target.mkdir()
                result = self.run_bootstrap(kind, *flags, "--apply", target=target)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual({p.name for p in (target / ".agents/skills").iterdir()}, expected)
                self.assertNotIn("bootstrap-project", expected)
                agents = (target / "AGENTS.md").read_text(encoding="utf-8")
                self.assertIn("## Work in this repository", agents)
                self.assertIn("## Change and delivery checks", agents)
                self.assertIn("Conventional Commits", agents)
                self.assertNotIn("OPTIONAL_INTEGRATION_MARKER", agents)
                for heading in ("## Protect assets and player data", "## Work safely"):
                    self.assertEqual(heading in agents, kind in ("unity", "unity-game"))
                for heading in ("## Protect Unreal packages", "## Verify Unreal changes"):
                    self.assertEqual(agents.count(heading), int(bool(expected & (UNREAL | {"blender-to-unreal"}))))
                self.assertEqual(agents.count("## Protect Blender sources"),
                                 int(bool(expected & BLENDER)))

    def test_targeted_bridge_bundle(self):
        flags = ("--only", "blender-to-unreal")
        before = self.snapshot()
        preview = self.run_bootstrap(None, *flags)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn(f".agents/skills/{INVENTORY.as_posix()}", preview.stdout)
        self.assertEqual(self.snapshot(), before)
        result = self.run_bootstrap(None, *flags, "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), {"blender-to-unreal"})
        self.assertFalse((self.target / "AGENTS.md").exists())
        source = self.library / "libraries/blender/skills" / INVENTORY
        self.assertEqual((self.target / ".agents/skills" / INVENTORY).read_bytes(),
                         source.read_bytes())

    def test_bridge_bundle_rejects_missing_or_unlisted_files(self):
        source = self.library / "libraries/blender/skills" / INVENTORY
        extra = source.with_name("private.txt")
        extra.touch()
        for problem in ("unlisted", "missing"):
            with self.subTest(problem=problem):
                if problem == "missing":
                    extra.unlink()
                    source.unlink()
                before = self.snapshot()
                result = self.run_bootstrap(None, "--only", "blender-to-unreal", "--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Check the bundle for blender-to-unreal", result.stderr)
                self.assertIn(problem, result.stderr.lower())
                self.assertEqual(self.snapshot(), before)

    def test_apply_and_idempotence(self):
        result = self.run_bootstrap("software", "--purpose", "Restore exhibits", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        agents = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Restore exhibits", agents)
        self.assertIn("Conventional Commits", agents)
        self.assertFalse((self.target / ".agents/skills/integration/dashboard").exists())
        before = self.snapshot()
        result = self.run_bootstrap("software", "--purpose", "Restore exhibits", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_integration_support_files(self):
        result = self.run_bootstrap("software", "--include", "integration", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        source = self.library / ".agents/skills/integration"
        dest = self.target / ".agents/skills/integration"
        for relative in SUPPORT:
            with self.subTest(relative=relative):
                self.assertEqual((dest / relative).read_bytes(), (source / relative).read_bytes())

    def test_integration_rejects_unexpected_or_missing_files(self):
        source = self.library / ".agents/skills/integration"
        for relative in ("dashboard/nested/.env", "dashboard/nested/.env.local",
                         "dashboard/unrelated.txt"):
            with self.subTest(extra=relative):
                path = source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("unexpected", encoding="utf-8")
                try:
                    before = self.snapshot()
                    result = self.run_bootstrap("software", "--include", "integration", "--apply")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.snapshot(), before)
                finally:
                    path.unlink()
                    if path.parent.name == "nested":
                        path.parent.rmdir()
        for relative in SUPPORT:
            with self.subTest(missing=relative):
                path = source / relative
                data = path.read_bytes()
                path.unlink()
                try:
                    before = self.snapshot()
                    result = self.run_bootstrap("software", "--include", "integration", "--apply")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.snapshot(), before)
                finally:
                    path.write_bytes(data)

    def test_existing_agents_preserved(self):
        agents = self.target / "AGENTS.md"
        agents.write_text("# Existing instructions\n", encoding="utf-8")
        result = self.run_bootstrap("software", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(agents.read_text(encoding="utf-8"), "# Existing instructions\n")
        self.assertEqual(self.installed(), CORE)

    def test_divergent_skill_aborts_without_writes(self):
        skill = self.target / ".agents/skills/code-reviewer/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Local work\n", encoding="utf-8")
        before = self.snapshot()
        self.assertNotEqual(self.run_bootstrap("software", "--apply").returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_inputs_do_not_write(self):
        for slug in ("unknown-skill", "../escape", "a/b", ".."):
            with self.subTest(slug=slug):
                before = self.snapshot()
                result = self.run_bootstrap("software", "--include", slug, "--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.snapshot(), before)
        before = self.snapshot()
        result = self.run_bootstrap("software", "--include", "integration", "--exclude", "handoff", "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)
        before = self.snapshot()
        result = self.run_bootstrap("software", "--apply", target=self.library)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_symlink_destination_aborts(self):
        outside = self.root / "outside"
        outside.mkdir()
        link = self.target / ".agents/skills/code-reviewer"
        link.parent.mkdir(parents=True)
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks unavailable")
        before = self.snapshot()
        self.assertNotEqual(self.run_bootstrap("software", "--apply").returncode, 0)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
