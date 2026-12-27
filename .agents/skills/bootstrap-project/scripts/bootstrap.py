"""Plan or apply a selection of project-local skills from an Agentic Workflows checkout."""

import argparse
from pathlib import Path
import re
import stat
import sys


CORE = {"code-reviewer", "verify-change", "coordinate-development", "handoff", "maintain-planning"}
GAME = {"prototype-stage", "review-gameplay", "optimize-performance"}
UNITY = {"unity-development", "unity-profiling"}
PROFILES = {
    "software": CORE,
    "game": CORE | GAME,
    "unity": CORE | UNITY,
    "unity-game": CORE | GAME | UNITY | {"verify-gameplay"},
    "unreal": CORE | {"unreal-content"},
    "unreal-game": CORE | GAME | {"unreal-content", "unreal-gameplay"},
    "blender": CORE | {"blender-authoring"},
}
ROOTS = (".agents/skills", "libraries/game-development/skills", "libraries/unity/skills",
         "libraries/unreal/skills", "libraries/blender/skills")
# Each new support file must be deliberately included. Never distribute local board
# data, credentials or captures that happen to be next to a reusable skill.
SUPPORT = {
    "blender-to-unreal": {"scripts/check_inventory.py"},
    "integration": {
        "dashboard/README.md", "dashboard/desk.py", "dashboard/app.js",
        "dashboard/brand.svg", "dashboard/index.html", "dashboard/style.css",
        "references/reporting.md",
    }
}


def plain(path):
    """Reject symlinks and Windows junctions, including broken targets."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Linked path, inspect manually: {path}")
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError(f"Unsupported file type: {path}")
    return True


def checked(root, relative):
    path = root
    for part in Path(relative).parts:
        path /= part
        plain(path)
    return path


def contents(folder):
    for path in sorted(folder.iterdir()):
        if path.name.lower() == ".env" or path.name.lower().startswith(".env."):
            raise ValueError(f"Remove private environment files from the skill bundle: {path}")
        if path.name in {".git", "__pycache__", ".DS_Store"} or path.suffix == ".pyc":
            continue
        plain(path)
        if path.is_dir():
            yield from contents(path)
        else:
            yield path


def skill(library, name):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or name == "bootstrap-project":
        raise ValueError(f"Invalid project skill: {name}")
    matches = [checked(library, Path(root) / name) for root in ROOTS]
    found = [folder for folder in matches if folder.is_dir()]
    if len(found) != 1:
        raise ValueError(f"Missing or ambiguous library skill: {name}")
    body = checked(found[0], "SKILL.md").read_text(encoding="utf-8-sig")
    header = body.split("---", 2)
    if len(header) != 3 or header[0] or f"name: {name}" not in header[1].splitlines():
        raise ValueError(f"Invalid skill header: {name}")
    description = re.search(r"^description: (.+)$", header[1], re.M)
    if not description:
        raise ValueError(f"No skill description: {name}")
    # Installed skills share one directory, even when sourced from different libraries.
    dependencies = set(re.findall(r"\]\(\.\./([a-z0-9-]+)/SKILL\.md(?:#[^)\s]*)?\)", header[2]))
    return found[0], description[1], dependencies


def resolve(library, requested, excluded):
    """Preflight all reachable skills once, before planning any target writes."""
    resolved = {}
    visiting = []

    def visit(name):
        chain = " -> ".join([*visiting, name])
        if name in excluded:
            raise ValueError(f"Excluded required skill: {chain}")
        if name in visiting:
            raise ValueError(f"Circular skill dependency: {chain}")
        if name in resolved:
            return
        try:
            source, description, dependencies = skill(library, name)
        except (OSError, ValueError) as error:
            raise ValueError(f"Cannot resolve {chain}: {error}") from error
        visiting.append(name)
        for dependency in sorted(dependencies):
            visit(dependency)
        visiting.pop()
        resolved[name] = source, description
        if name not in requested:
            print("Dependency:", chain)

    for name in sorted(requested):
        visit(name)
    return resolved


def guidance(library, kind, purpose, catalog, selected):
    def section(template, heading):
        value = checked(library, f"templates/AGENTS.{template}.md").read_text(encoding="utf-8-sig")
        marker = f"## {heading}\n"
        if marker not in value:
            raise ValueError(f"Check {template} template heading: {heading}")
        body = value.split(marker, 1)[1].split("\n## ", 1)[0].strip()
        if not body:
            raise ValueError(f"Empty template section: {heading}")
        return marker + "\n" + body

    parts = ["# Project instructions"]
    if purpose:
        parts.append("Project goal — " + " ".join(purpose.split()))
    parts.extend([section("project", "Work in this repository"),
                  section("project", "Change and delivery checks"),
                  "Keep changes local unless publication is authorized. Follow the project's actual test and build commands. Report unresolved checks and validation gaps."])
    if kind in ("unity", "unity-game"):
        parts += [section("unity", "Protect assets and player data"), section("unity", "Work safely")]
    if kind in ("unreal", "unreal-game") or {"unreal-content", "unreal-gameplay", "blender-to-unreal"} & selected:
        parts += [section("unreal", "Protect Unreal packages"), section("unreal", "Verify Unreal changes")]
    if kind == "blender" or {"blender-authoring", "blender-to-unreal"} & selected:
        parts.append(section("blender", "Protect Blender sources"))
    if catalog:
        parts.append("## Local skills\n\n" + "\n".join(catalog))
    return "\n\n".join(parts) + "\n"


def prepare(args):
    if not args.target.is_dir() or not args.library.is_dir():
        raise ValueError("Use existing project and library directories")
    plain(args.target)
    base = args.library.resolve(strict=True)
    target = args.target.resolve(strict=True)
    if target == base or target in base.parents or base in target.parents or target.parent == target:
        raise ValueError("Choose a separate target outside the library")
    if args.only:
        if args.include or args.exclude or args.purpose:
            raise ValueError("Use --only once per skill without profile options")
        names = set(args.only)
    else:
        defaults = PROFILES[args.kind]
        if set(args.exclude) - defaults or set(args.include) & set(args.exclude):
            raise ValueError("Exclude only default skills that are not explicitly included")
        names = (defaults | set(args.include)) - set(args.exclude)
    resolved = resolve(base, names, set(args.exclude))
    for relative in (".agents", ".agents/skills"):
        folder = checked(target, relative)
        if folder.exists() and not folder.is_dir():
            raise ValueError(f"Expected a directory: {folder}")
    pending, catalog = {}, []
    for name in sorted(resolved):
        source, description = resolved[name]
        dest = checked(target, Path(".agents/skills") / name)
        catalog.append(f"- [${name}](.agents/skills/{name}/SKILL.md) — {description}")
        present = dest.exists()
        if present and not dest.is_dir():
            raise ValueError(f"Destination is not a directory: {dest}")
        expected = {"SKILL.md"} | SUPPORT.get(name, set())
        actual = {item.relative_to(source).as_posix() for item in contents(source)}
        if actual != expected:
            raise ValueError(f"Check the bundle for {name}. Missing {sorted(expected - actual)}, "
                             f"unlisted {sorted(actual - expected)}")
        for relative in sorted(expected):
            path = checked(dest, relative)
            data = (source / relative).read_bytes()
            if present:
                if not path.is_file() or path.read_bytes() != data:
                    raise ValueError(f"Existing skill differs, reconcile before applying: {dest}")
            else:
                pending[path] = data
        print("Keep" if present else "Add", name)

    instructions = checked(target, "AGENTS.md")
    if args.skills_only or args.only:
        print("Skip AGENTS.md")
    elif instructions.exists():
        if not instructions.is_file():
            raise ValueError("AGENTS.md is not a regular file")
        print("Keep existing AGENTS.md. Review for compatible additions.")
    else:
        body = guidance(base, args.kind, args.purpose, catalog, resolved.keys())
        pending[instructions] = body.encode("utf-8")
        print("Create AGENTS.md\n\n" + body)

    for path in pending:
        print("  +", path.relative_to(target).as_posix())
    if args.apply:
        for path, data in pending.items():
            checked(target, path.relative_to(target))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        print(f"Created {len(pending)} file(s) in {target}")
    else:
        print(f"Preview only. {len(pending)} new file(s) in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--kind", choices=PROFILES)
    selection.add_argument("--only", action="append", metavar="SKILL",
                           help="Install named skills and dependencies only. Repeat for multiple skills.")
    parser.add_argument("--purpose", default="")
    parser.add_argument("--skills-only", action="store_true", help="Skip creating AGENTS.md")
    parser.add_argument("--include", action="append", default=[], metavar="SKILL")
    parser.add_argument("--exclude", action="append", default=[], metavar="DEFAULT_SKILL")
    parser.add_argument("--apply", action="store_true", help="Create missing files after preflight")
    args = parser.parse_args()
    try:
        prepare(args)
    except (OSError, ValueError) as error:
        sys.exit(f"Bootstrap stopped. Inspect the target before retrying. {error}")


if __name__ == "__main__":
    main()
