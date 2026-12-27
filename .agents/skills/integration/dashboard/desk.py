"""Integration Desk. One coordinator writes a private board, browsers read a projection."""

import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
from threading import Lock, Thread
import time
from uuid import UUID
from xml.etree import ElementTree


ASSETS = Path(__file__).resolve().parent
FILES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"), "/brand.svg": ("brand.svg", "image/svg+xml")}
STAGES = {
    "feature": ["Implementation", "Review", "Verification", "Handoff"],
    "plan": ["Scope", "Shared decisions", "Handoff"],
    "integration": ["Collect revisions", "Merge", "Review", "Final verification", "Ready for handoff"],
}
STATES = ("pending", "running", "passed", "failed", "blocked", "reused", "stale")
MEDIA = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp",
         ".mp4": "video/mp4", ".webm": "video/webm"}
ICONS = {".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon",
         ".webp": "image/webp", ".jpg": "image/jpeg"}
ICON_LIMIT = 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def installed_project():
    # Boards live outside the checkout. Ignore user-level and nonstandard installs.
    skills = ASSETS.parent.parent
    root = skills.parent.parent
    if skills.name == "skills" and skills.parent.name == ".agents" and root.name and root != Path.home().resolve():
        return root
    return None


def installed_project_name():
    root = installed_project()
    return root.name if root else "Project"


def project(key, title, kind):
    steps = [{"title": name, "status": "pending", "note": ""} for name in STAGES[kind]]
    return dict(id=key, title=title, branch="", revision="", thread="", current="Queued",
                next="", blocker="", updated=now(), events=[], runs=[],
                objectives=[dict(id=kind, title="Milestones", steps=steps)])


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def agent_snapshot(parser):
    try:
        agents = json.load(sys.stdin.buffer)
    except (ValueError, UnicodeError):
        parser.error("Pipe a JSON array of subagents to --agents")
    if not isinstance(agents, list):
        parser.error("Expected a subagent array")
    seen = set()
    fields = {"id", "name", "role", "task", "status", "model", "effort", "assignment", "result"}
    for agent in agents:
        if (not isinstance(agent, dict) or set(agent) - fields
                or not all(isinstance(v, str) for v in agent.values())
                or not all(agent.get(k, "").strip() for k in ("id", "name", "task"))
                or agent["id"] in seen):
            parser.error("Use unique subagent IDs, names, tasks and supported text fields")
        seen.add(agent["id"])
        if agent.setdefault("status", "unknown") not in (
                "running", "pending", "blocked", "failed", "completed", "cancelled", "unknown"):
            parser.error("Unsupported subagent status")
    return agents


def duration(value):
    if type(value) in (int, float) and 0 <= value <= sys.float_info.max:
        return value
    return None


def verification_metrics(run, data):
    """Optional display fields from a matched report. Never open paths from it."""
    for key in ("elapsedSeconds", "waitSeconds"):
        value = duration(data.get(key))
        if value is not None:
            run[key] = value
    if data.get("execution") in ("Sequential", "Parallel"):
        run["execution"] = data["execution"]
    suites = []
    if isinstance(data.get("testCounts"), list):
        for suite in data["testCounts"]:
            if not isinstance(suite, dict) or not safe_label(suite.get("name")):
                continue
            counts = {key: suite.get(key) for key in ("total", "passed", "failed", "skipped")}
            if (all(type(n) is int and 0 <= n <= 2**53 - 1 for n in counts.values())
                    and sum(counts[k] for k in ("passed", "failed", "skipped")) <= counts["total"]):
                suites.append(dict(name=suite["name"], **counts))
    if suites:
        run["testCounts"] = suites


def verification(entry, revision, *, evidence=False):
    """Expose only named checks, states and optional metrics. Logs never establish a pass."""
    folder = Path(entry["folder"])
    run = dict(id=folder.name, task="Verification", status="stale", steps=[])
    if entry["revision"] != revision or not revision:
        return run
    result = folder / "results.json"
    try:
        if not result.exists():
            logs = sorted(folder.glob("*.txt"), key=lambda p: p.stat().st_mtime)
            if logs and time.time() - logs[-1].stat().st_mtime < 900:
                run["status"] = "running"
            run["steps"] = [dict(name=p.stem, status="observed") for p in logs
                            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,60}", p.stem)]
            return run
        raw = result.read_bytes()
        data = json.loads(raw.decode("utf-8-sig"))
        if data["id"] != folder.name or data["commit"] != revision:
            return run
        verification_metrics(run, data)
        raw_steps = data["steps"]
        if not isinstance(raw_steps, list):
            return run
        steps = []
        for step in raw_steps:
            if not isinstance(step, dict):
                continue
            name, state = step.get("step"), step.get("status")
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,60}", name):
                continue
            state = state.lower() if isinstance(state, str) else "stale"
            steps.append(dict(name=name, status=state if state in STATES else "stale"))
            seconds = duration(step.get("seconds"))
            if seconds is not None:
                steps[-1]["seconds"] = seconds
        state = data["status"].lower()
        if state == "passed" and (data.get("error") or data.get("failures")
                                  or not steps or len(steps) != len(raw_steps)
                                  or any(s["status"] not in ("passed", "reused") for s in steps)):
            state = "stale"
        if re.fullmatch(r"[A-Za-z0-9_-]+", data["task"]):
            run.update(task=data["task"], steps=steps,
                       status=state if state in ("passed", "failed", "stale") else "stale")
        if evidence:
            # Only normalized, complete reports can support a cross-run claim.
            required = data["required"]
            completed = datetime.fromisoformat(data["completedAt"])
            if (completed.tzinfo is None or not isinstance(required, list) or not required
                    or not all(isinstance(name, str) and re.fullmatch(
                        r"[A-Za-z][A-Za-z0-9_-]{0,60}", name) for name in required)
                    or len(steps) != len(raw_steps) or len({s["name"] for s in steps}) != len(steps)
                    or any(s["status"] not in ("passed", "failed", "reused") for s in steps)
                    or any(data.get(key) for key in ("filter", "testFilter", "partial", "parallelSteps"))):
                return run
            # Compare report claims only against a path already attached by the owner.
            # Never open a path from a report or publish it in the browser projection.
            reused = {s["step"]: (s.get("from"), s.get("directory")) for s in raw_steps
                      if s["status"].lower() == "reused"}
            run["_proof"] = dict(required=required, completed=completed, digest=sha256(raw).hexdigest(),
                                 folder=str(folder), reused=reused)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass  # File unavailable or still being written. Retry on the next refresh.
    return run


def combined_evidence(item, parent):
    """The owner verifies inclusion. Reports prove order and named check outcomes."""
    if (item["objectives"][0]["id"] != "feature" or item.get("mode", "active") != "active"
            or not item["runs"] or not parent["runs"]):
        return None
    original, combined = item["runs"][0], parent["runs"][0]
    before, after = original.get("_proof"), combined.get("_proof")
    if (not before or not after or original["status"] != "failed" or combined["status"] != "passed"
            or after["completed"] <= before["completed"]):
        return None
    failed = {s["name"] for s in original["steps"] if s["status"] == "failed"}
    passed = {s["name"] for s in combined["steps"] if s["status"] == "passed"}
    covered = {s["name"] for s in combined["steps"]}
    if not failed or not failed <= passed or not set(before["required"] + after["required"]) <= covered:
        return None

    def snapshot(run):
        # Preserve old decisions when a report gains a richer display. The digest
        # still covers the complete original report, including optional metrics.
        return dict(id=run["id"], task=run["task"], status=run["status"],
                    steps=[dict(name=step["name"], status=step["status"]) for step in run["steps"]])

    return dict(revision=item["revision"], candidate=parent["revision"],
                original=snapshot(original), combined=snapshot(combined),
                digests=[before["digest"], after["digest"]])


def latest(project):
    runs = project["runs"][:1]
    return dict(project, runs=[verification(r, project["revision"], evidence=True) for r in runs])


RELEASE_TASKS = ("Release", "Final")


def current_credit(item, parent, mode):
    expected = item["reconciliations"][0]["evidence"]
    if mode is True:
        return combined_evidence(item, parent) == expected
    if mode != "release" or len(parent["runs"]) < 2:
        return False
    release, source = parent["runs"][:2]
    if (source["task"] in RELEASE_TASKS or release["task"] not in RELEASE_TASKS
            or release["status"] != "passed" or release["id"] == source["id"]
            or combined_evidence(item, dict(parent, runs=[source])) != expected):
        return False
    proof, prior = release.get("_proof"), source["_proof"]
    if not proof or proof["completed"] <= prior["completed"]:
        return False
    required = set(item["runs"][0]["_proof"]["required"] + proof["required"])
    if not required <= {s["name"] for s in release["steps"]}:
        return False
    # Each previously failed check must reuse the exact owner-confirmed run.
    for step in expected["original"]["steps"]:
        if step["status"] == "failed":
            origin = proof["reused"].get(step["name"])
            if origin != (source["id"], prior["folder"]):
                return False
    item["creditedRelease"] = release["id"]
    return True


def reconcile(item, parent, args, parser):

    evidence = combined_evidence(latest(item), latest(parent))
    if (not evidence or args.revision != evidence["revision"] or args.candidate != evidence["candidate"]
            or args.run_id != evidence["combined"]["id"] or not args.scope.strip()):
        parser.error("Require matching active feature and candidate, scope, and a newer complete "
                     "integration pass covering the failed checks and both required lists")
    step = item["objectives"][0]["steps"][2]
    if step["status"] not in ("failed", "pending", "passed"):
        parser.error("Resolve blocked, running or stale Verification before reconciliation")
    history = item.setdefault("reconciliations", [])
    record = dict(evidence=evidence, scope=args.scope.strip(), previous=step.copy())
    if not history or history[0] != record:
        history.insert(0, record)
    item["useIntegration"] = True
    item["updated"] = now()


def media_folder(board):
    return board.with_name(board.name + ".media")


def snapshot_media(board, suffix, chunks):
    folder = media_folder(board)
    folder.mkdir(exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError("Media directory must be local to this board")
    digest = sha256()
    with NamedTemporaryFile(dir=folder, delete_on_close=False) as temp:
        for chunk in chunks:
            digest.update(chunk)
            temp.write(chunk)
        temp.close()
        name = digest.hexdigest() + suffix
        target = folder / name
        if not target.exists():
            Path(temp.name).replace(target)
    return name


def matches_header(suffix, header):
    signatures = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff",
                  ".ico": b"\0\0\1\0", ".webm": b"\x1aE\xdf\xa3"}
    if suffix == ".webp":
        return header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    if suffix == ".mp4":
        return header[4:8] == b"ftyp"
    return header.startswith(signatures[suffix])


def find_project_icon():
    root = installed_project()
    if root:
        for stem in (".agents/dashboard-icon", "public/favicon", "favicon"):
            for suffix in (*ICONS, ".jpeg"):
                path = root / (stem + suffix)
                if path.is_file() and path.resolve() == path:
                    return path
    return None


def initials_icon(name):
    letters = "".join(word[0] for word in re.findall(r"[^\W_]+", name)[:2]).upper()[:2] or "P"
    colors = ("#bfadff", "#67efd0", "#ffbe66", "#8cddff", "#fc9279")
    color = colors[sha256(name.casefold().encode()).digest()[0] % len(colors)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
            f'<rect x="2" y="2" width="44" height="44" rx="12" fill="{color}"/>'
            f'<text x="24" y="33" text-anchor="middle" font-family="sans-serif" font-size="24" '
            f'font-weight="bold" fill="#141031">{letters}</text></svg>').encode()


def read_icon(path):
    suffix = path.suffix.lower()
    if suffix == ".jpeg":
        suffix = ".jpg"
    if suffix not in ICONS or not path.is_file():
        raise ValueError("Choose a local SVG, PNG, ICO, WebP or JPEG icon")
    with path.open("rb") as stream:
        data = stream.read(ICON_LIMIT + 1)
    if len(data) > ICON_LIMIT:
        raise ValueError("Choose an icon of at most 1 MiB")
    if suffix == ".svg":
        xml = data.decode("utf-8-sig")
        if "<!ENTITY" in xml or ElementTree.fromstring(xml).tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError("Choose a standalone SVG without entity declarations")
    elif not matches_header(suffix, data):
        raise ValueError("Icon format does not match its extension")
    return data, suffix


def set_icon(board, owner, choice, parser):
    try:
        source = find_project_icon() if choice is None else choice
        if source is None or source == "merge":
            owner.pop("projectIcon", None)
            owner.pop("useInitials", None)
            return
        if source == "initials":
            data, suffix = initials_icon(owner.get("projectName") or installed_project_name()), ".svg"
        else:
            data, suffix = read_icon(Path(source))
        owner["projectIcon"] = snapshot_media(board, suffix, [data])
        if source == "initials":
            owner["useInitials"] = True
        else:
            owner.pop("useInitials", None)
    except (OSError, ValueError, ElementTree.ParseError) as error:
        if choice is not None:
            parser.error(f"Cannot set dashboard icon: {error}")
        print("Project icon unavailable. Using Merge.", file=sys.stderr)


def attach(board, item, args, parser):
    """Snapshot explicit captures before their worktrees or logs disappear."""
    source = args.file
    suffix = source.suffix.lower()
    if suffix == ".jpeg":
        suffix = ".jpg"
    if suffix not in MEDIA or not source.is_file() or not args.caption.strip():
        parser.error("Choose a PNG, JPEG, WebP, MP4 or WebM file and a caption")
    with source.open("rb") as stream:
        if not matches_header(suffix, stream.read(12)):
            parser.error("Capture format does not match the file extension")
        stream.seek(0)
        try:
            name = snapshot_media(board, suffix, iter(lambda: stream.read(1024 * 1024), b""))
        except ValueError as error:
            parser.error(str(error))
    capture = dict(id=name, url="/media/" + name, kind=MEDIA[suffix].split("/")[0],
                   caption=args.caption.strip(), revision=args.revision or "", at=now())
    item["media"] = [capture] + [m for m in item.get("media", []) if m["id"] != name]
    item["updated"] = capture["at"]


SESSION_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
_session_paths = {}
_session_lock = Lock()


def session_path(session_id):
    """Find only the requested session, caching misses briefly."""
    root = (Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser() / "sessions").resolve()
    key = (root, session_id.lower())
    with _session_lock:
        cached, checked = _session_paths.get(key, (None, float('-inf')))
        if cached is not None and cached.resolve() == cached and cached.is_file():
            return cached
        if cached is None and checked and time.monotonic() - checked < 5:
            return None
        try:
            matches = (p for p in root.glob("????/??/??/rollout-*-" + key[1] + ".jsonl")
                       if p.resolve() == p and p.is_file())
            found = max(matches, default=None)
        except OSError:
            found = None
        if len(_session_paths) >= 512:
            _session_paths.clear()
        _session_paths[key] = (found, time.monotonic())
        return found


# Standard short-context USD per million input, cached input and output tokens.
# https://developers.openai.com/api/docs/pricing.md (2026-12-23)
RATES = {
    "gpt-6.3-astra": (8, .4, 40), "gpt-6.2-astra": (8, .4, 40), "gpt-6-astra": (10, 1, 50),
    "gpt-6.2-sol": (2, .1, 10), "gpt-6.1-sol": (2, .1, 10), "gpt-6-sol": (2, .2, 10),
    "gpt-6.1-terra": (1, .05, 5), "gpt-6-luna": (.1, .01, .5),
    "gpt-5.6-sol": (5, .5, 30), "gpt-5.6-terra": (2, .2, 12), "gpt-5.6-luna": (.2, .02, 1.2),
    "gpt-5.5": (5, .5, 30), "gpt-5.4": (2.5, .25, 15), "gpt-5.4-mini": (.75, .075, 4.5),
}


SPLIT_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens")


def token_split(usage):
    if not isinstance(usage, dict):
        return None
    inputs, cached, outputs = (usage.get(key) for key in SPLIT_KEYS)
    total = usage.get("total_tokens")
    if (not all(type(n) is int and 0 <= n < 2**53 for n in (inputs, cached, outputs, total))
            or cached > inputs or inputs + outputs != total):
        return None
    return inputs, cached, outputs


def estimate_cost(usage, model):
    rates = RATES.get(model.strip().lower()) if isinstance(model, str) else None
    split = token_split(usage)
    if not rates or split is None:
        return None
    inputs, cached, outputs = split
    # Reasoning is already part of output. Round only after summing in the UI.
    return ((inputs - cached) * rates[0] + cached * rates[1] + outputs * rates[2]) / 1_000_000


@lru_cache(maxsize=512)
def session_tokens(path, size, modified):
    """Read a bounded tail and return the latest cumulative usage."""
    try:
        with path.open("rb") as stream:
            offset = max(0, size - 4 * 1024 * 1024)
            stream.seek(offset)
            lines = stream.read(4 * 1024 * 1024).splitlines()
        for line in reversed(lines):
            if b'"token_count"' not in line:
                continue
            try:
                event = json.loads(line)
                payload = event.get("payload", {})
                if event.get("type") != "event_msg" or payload.get("type") != "token_count":
                    continue
                usage = payload["info"]["total_token_usage"]
                total = usage["total_tokens"]
                if type(total) is int and total >= 0:
                    return usage
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    except OSError:
        pass
    return None


def safe_label(value):
    return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,80}", value) else None


def timestamp(value):
    """Normalize RFC 3339 observations before comparing or exposing them."""
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})", value):
        return ""
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        return ""


@lru_cache(maxsize=512)
def activity_index(path):
    # Each append advances this session's cursor. Retain structured observations only.
    return Lock(), {}


def session_activity(path, size, modified):
    """Keep early delegations even after the owning conversation grows beyond the tail."""
    lock, index = activity_index(path)
    with lock:
        return read_activity(path, size, modified, index)


def read_activity(path, size, modified, index):
    try:
        with path.open("rb") as stream:
            stat = os.fstat(stream.fileno())
            identity = (stat.st_dev, stat.st_ino)
            if index.get("identity") != identity or size < index["size"] or (
                    size == index["size"] and modified != index["modified"]):
                index.clear()
            elif size == index["size"]:
                return index["result"]
            previous = index.get("result", {})
            result = dict(previous, agents={k: v.copy() for k, v in previous.get("agents", {}).items()})
            offset = index.get("offset", 0)
            stream.seek(offset)
            while stream.tell() < size:
                line = stream.readline(min(size - stream.tell(), 1024 * 1024))
                if not line:
                    break
                if not line.endswith(b"\n") and stream.tell() < size:
                    # Skip large message bodies without buffering the entire record.
                    while line and not line.endswith(b"\n") and stream.tell() < size:
                        line = stream.readline(min(size - stream.tell(), 1024 * 1024))
                    if line.endswith(b"\n"):
                        offset = stream.tell()
                    continue
                if line.endswith(b"\n"):
                    offset = stream.tell()
                if not any(marker in line for marker in (b'"turn_context"', b'"task_started"',
                        b'"task_complete"', b'"turn_aborted"', b'"SubAgentActivity"')) and not (
                        b'"token_count"' in line[:256] or b'"item_completed"' in line[:256]):
                    continue
                try:
                    event = json.loads(line)
                    payload = event.get("payload", {})
                    at = timestamp(event.get("timestamp"))
                    if not at:
                        continue
                    if event.get("type") == "turn_context":
                        for key in ("model", "effort"):
                            if safe_label(payload.get(key)):
                                result[key] = payload[key]
                                result[key + "At"] = at
                    if event.get("type") != "event_msg":
                        continue
                    kind = payload.get("type")
                    if kind in ("token_count", "item_completed"):
                        result["lastSeen"] = max(result.get("lastSeen", ""), at)
                    if kind in ("task_started", "task_complete", "turn_aborted"):
                        if at < result.get("at", ""):
                            continue
                        turn = payload.get("turn_id")
                        if kind == "turn_aborted" or (
                                kind == "task_started" and result.get("status") == "running"
                                and at > result["at"] and (not turn or turn != result.get("turn"))):
                            # A restart without a close supersedes unfinished work.
                            # Silence alone never implies that a long job stopped.
                            result["interruptedAt"] = at
                        result["turn"] = turn
                        result["status"] = {"task_started": "running", "task_complete": "completed",
                                            "turn_aborted": "cancelled"}[kind]
                        result["at"] = at
                    item = payload.get("item", {})
                    if kind != "item_completed" or item.get("type") != "SubAgentActivity":
                        continue
                    agent_id, agent_path = item.get("agent_thread_id"), item.get("agent_path")
                    if (not isinstance(agent_id, str) or not SESSION_ID.fullmatch(agent_id)
                            or not isinstance(agent_path, str)
                            or not re.fullmatch(r"/[A-Za-z0-9_/-]{1,79}", agent_path)
                            or agent_path == "/root"):
                        continue
                    agent = result["agents"].setdefault(agent_id.lower(), {"path": agent_path})
                    status = {"started": "running", "completed": "completed", "failed": "failed",
                              "interrupted": "cancelled"}.get(item.get("kind"))
                    if status:
                        agent.update(status=status, at=at)
                    for source, key in (("model", "model"), ("reasoning_effort", "effort")):
                        if safe_label(item.get(source)):
                            agent[key] = item[source]
                except (ValueError, TypeError, AttributeError):
                    continue
            index.update(identity=identity, size=size, modified=modified, offset=offset, result=result)
    except OSError:
        return {}
    return result


def local_activity(session_id):
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        return {}
    try:
        path = session_path(session_id)
        if path:
            stat = path.stat()
            return session_activity(path, stat.st_size, stat.st_mtime_ns)
    except OSError:
        pass
    return {}


def canonical_agents(agents, delegations):
    """Resolve only unambiguous parent-local paths. Explicit UUID metadata wins."""
    paths = {}
    for session, entry in delegations.items():
        path = entry["path"].lower()
        paths[path] = session if path not in paths else None
    result = {}
    for agent in agents:
        key = agent["id"].lower()
        session = paths.get(key) or key
        if session != key:
            agent["id"] = session
            result.setdefault(session, agent)
        else:
            result[session] = agent
    return result


def agent_signal(observation, child, boundary):
    """Choose the newest turn event, even when only the parent recorded the end."""
    parent_at = observation.get("at", "")
    child_at = child.get("at", "")
    source = child if child_at and child_at >= parent_at else observation
    at, status = max(parent_at, child_at), source.get("status")
    if status == "running" and observation:
        at = max(at, child.get("lastSeen", ""))
    if status == "running" and observation and at < boundary:
        return boundary, "unknown"
    return at, status


def project_activity(item, activity, owners, signals, removed):
    """Overlay observations on the board projection without writing the private board."""
    observed = bool(activity.get("status") or activity.get("model") or activity.get("effort") or activity.get("agents"))
    for key in ("model", "effort"):
        context_at = timestamp(activity.get(key + "At"))
        manual_at = timestamp(item.get(key + "Updated")) or timestamp(item.get("updated"))
        if key in activity and context_at and (context_at > manual_at or not item.get(key)):
            item[key] = activity[key]
    snapshot = timestamp(item.get("agentsUpdated")) or timestamp(item.get("updated"))
    delegations = activity.get("agents", {})
    for session in delegations:
        owners.setdefault(session, item)
    agents = canonical_agents(item.get("agents", []), delegations)
    boundary = activity.get("interruptedAt", "")
    for agent_id in dict.fromkeys((*agents, *delegations)):
        # Resolve paths first so a saved alias cannot resume polling a removed UUID.
        if agent_id in removed:
            agents.pop(agent_id, None)
            continue
        observation = delegations.get(agent_id, {})
        observed_at = observation.get("at", "")
        child = local_activity(agent_id)
        observed |= bool(child.get("at") or child.get("model") or child.get("effort"))
        agent = agents.get(agent_id)
        baseline = snapshot if agent else ""
        if agent is None:
            name = observation["path"].rsplit("/", 1)[-1].replace("_", " ").title()
            agent = agents[agent_id] = dict(id=agent_id, name=name, task="Subagent", status="unknown")

        # Compare lifecycle events separately from model timestamps and board edits.
        at, status = agent_signal(observation, child, boundary)
        if status:
            # Fresh activity can revive a registered row, but only a newer
            # lifecycle event can supersede a manual subagent outcome.
            lifecycle_at = max(observed_at, child.get("at", ""))
            if lifecycle_at > baseline or agent.get("status") in ("running", "unknown"):
                agent["status"] = status
            if observation and (agent_id not in signals or at > signals[agent_id][0]):
                signals[agent_id] = at, status
        for key in ("model", "effort"):
            context = child.get(key + "At", "")
            source = child if key in child and (context >= observed_at or key not in observation) else observation
            if key in source and (not agent.get(key) or (context if source is child else observed_at) > baseline):
                agent[key] = source[key]
            at = max(at, context)
        if at:
            item["agentsUpdated"] = max(timestamp(item.get("agentsUpdated")), at)
    item["agents"] = list(agents.values())
    return observed


def reconcile_roster(projects, removed=()):
    """An explicit thread owns its row. Prefer the recorded parent over a copied snapshot."""
    owners = {(item.get("thread") or "").lower(): item for item in projects}
    signals = {}
    observed = False
    observations = [(item, local_activity(item.get("thread"))) for item in projects]
    for item, activity in observations:
        observed |= project_activity(item, activity, owners, signals, removed)
    for item, activity in observations:
        # Compare the winning turn event with the original board state only once.
        # A parent can record a restart before the child's journal catches up.
        thread = (item.get("thread") or "").lower()
        state = item.get("threadStatus")
        if state not in ("blocked", "failed", "completed"):
            at, status = signals.get(thread, (timestamp(activity.get("at")), activity.get("status")))
            status_at = timestamp(item.get("threadStatusUpdated")) or timestamp(item.get("updated"))
            closed = thread in signals and status != "running"
            if at and (at > status_at or state == "running" or closed):
                item["threadStatus"] = "running" if status == "running" else "idle"
        agents = []
        for agent in item["agents"]:
            key = agent["id"].lower()
            if SESSION_ID.fullmatch(key) and (key == thread or owners.setdefault(key, item) is not item):
                continue
            agents.append(agent)
        item["agents"] = agents
    return observed


def add_live_tokens(target, session_id):
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        return False  # Keep explicitly supplied sample values for non-session IDs.
    target.pop("tokens", None)
    target.pop("costUsd", None)
    try:
        path = session_path(session_id)
        if path is not None:
            stat = path.stat()
            usage = session_tokens(path, stat.st_size, stat.st_mtime_ns)
            if usage is not None:
                target["tokens"] = usage["total_tokens"]
                cost = estimate_cost(usage, target.get("model"))
                if cost is not None:
                    target["costUsd"] = cost
                return True
    except OSError:
        pass
    return False


def public_board(path):
    rows = read(path)
    removed = {p["thread"].lower() for p in rows if p.get("mode") == "removed" and p.get("thread")}
    projects = [p for p in rows if p.get("mode") != "removed"]
    parent = next((p for p in projects if p["id"] == "integration"), None)
    if parent and not parent.get("projectName"):
        parent["projectName"] = installed_project_name()
    if parent and "projectIcon" in parent:
        icon = parent["projectIcon"]
        if (not isinstance(icon, str) or not re.fullmatch(r"[0-9a-f]{64}\.[a-z]+", icon)
                or Path(icon).suffix not in ICONS or not (media_folder(path) / icon).is_file()):
            parent.pop("projectIcon")
    for item in projects:
        item["runs"] = [verification(r, item["revision"], evidence=i == 0 or (item is parent and i == 1))
                        for i, r in enumerate(item["runs"])]
    for item in projects:
        history = item.get("reconciliations", [])
        mode = item.pop("useIntegration", False)
        if mode and parent and history and current_credit(item, parent, mode):
            item["objectives"][0]["steps"][2].update(
                status="passed", note=history[0]["scope"], integrated=True)
            item["integrated"] = True
        for record in history:
            record["evidence"].pop("digests", None)
    observed = False
    for item in projects:
        for run in item["runs"]:
            run.pop("_proof", None)
        observed |= any("testCounts" in run or "elapsedSeconds" in run for run in item["runs"])
    observed |= reconcile_roster(projects, removed)
    for item in projects:
        observed |= add_live_tokens(item, item.get("thread"))
        for agent in item.get("agents", []):
            observed |= add_live_tokens(agent, agent.get("id"))
    return {"projects": projects, "metricsAvailable": observed}


def clear_metric_caches():
    with _session_lock:
        _session_paths.clear()
    session_tokens.cache_clear()
    activity_index.cache_clear()


class MetricProjection:
    """Collect metrics on a schedule and on demand for all dashboard clients."""

    def __init__(self, board):
        self.board = board
        self.lock = Lock()
        self.snapshot = None
        self.board_version = None
        self.checked_at = float("-inf")
        self.synced_at = None

    def read(self, force=False):
        with self.lock:
            version = self.board.stat().st_mtime_ns
            # An attached report can change independently of the board. Revalidate
            # evidence on every poll while a run is attached.
            if (force or self.snapshot is None or version != self.board_version
                    or any(p.get("runs") for p in self.snapshot["projects"])
                    or time.monotonic() - self.checked_at >= 10):
                if force:
                    # A manual refresh rereads the metric sources even if their
                    # file metadata is unchanged.
                    clear_metric_caches()
                snapshot = public_board(self.board)
                self.snapshot = snapshot
                self.board_version = version
                self.checked_at = time.monotonic()
                if snapshot["metricsAvailable"]:
                    self.synced_at = now()
            return dict(self.snapshot, metricsSyncedAt=self.synced_at)


def milliseconds(value):
    stamp = timestamp(value)
    if stamp:
        return (datetime.fromisoformat(stamp) - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(milliseconds=1)
    return None


class TokenHistory:
    """Keep numeric increments and model IDs only. Resume at the last complete JSONL record."""

    def __init__(self):
        self.offset = self.total = 0
        self.split = (0, 0, 0)
        self.identity = None
        self.model = "Unknown"
        self.starts = []
        self.samples = []
        self.partial = False

    def add_usage(self, at, usage):
        total = usage["total_tokens"]
        if type(total) is not int or total < self.total or at is None:
            # Keep the token high-water mark, but never price across a reset or skipped sample.
            self.partial = True
            self.split = None
            return
        split = token_split(usage)
        if total == self.total:
            if split is not None:
                self.split = split
            return
        delta = total - self.total
        cost = None
        if self.split is not None and split is not None:
            changes = {key: new - old for key, new, old in zip(SPLIT_KEYS, split, self.split)}
            cost = estimate_cost(dict(changes, total_tokens=delta), self.model)
        self.samples.append((at, delta, self.model, cost))
        self.total, self.split = total, split

    def update(self, path):
        with path.open("rb") as stream:
            stat = os.fstat(stream.fileno())
            identity = (stat.st_dev, stat.st_ino)
            if self.identity != identity or stat.st_size < self.offset:
                self.__init__()
                self.identity = identity
            stream.seek(self.offset)
            while stream.tell() < stat.st_size:
                line = stream.readline(1024 * 1024)
                if not line.endswith(b"\n"):
                    # Ignore oversized message bodies, but retry incomplete writes next time.
                    while line and not line.endswith(b"\n"):
                        line = stream.readline(1024 * 1024)
                    if not line:
                        break
                    self.offset = stream.tell()
                    continue
                self.offset = stream.tell()
                if not any(tag in line for tag in (b'"token_count"', b'"turn_context"', b'"task_started"')):
                    continue
                try:
                    event = json.loads(line)
                    payload = event["payload"]
                    if event["type"] == "turn_context":
                        self.model = safe_label(payload.get("model")) or "Unknown"
                    elif event["type"] == "event_msg" and payload.get("type") == "task_started":
                        at = milliseconds(event.get("timestamp"))
                        if at is not None:
                            self.starts.append(at)
                    elif event["type"] == "event_msg" and payload.get("type") == "token_count":
                        info = payload.get("info")
                        if not info:
                            continue
                        self.add_usage(milliseconds(event.get("timestamp")), info["total_token_usage"])
                except (ValueError, KeyError, TypeError, AttributeError):
                    self.partial = True
                    self.split = None


def integration_start(owner, history):
    # Older boards have no immutable start. Find the owner's turn containing the earliest board event.
    anchor = milliseconds(owner.get("startedAt"))
    if anchor is not None:
        return anchor
    anchor = min((t for event in owner.get("events", []) if (t := milliseconds(event.get("at"))) is not None),
                 default=milliseconds(owner.get("updated")))
    if anchor is not None and history:
        return max((t for t in history.starts if t <= anchor), default=anchor)
    return anchor


def usage_ids(item):
    yield (item.get("thread") or "").lower()
    for agent in item.get("agents", []):
        yield (agent.get("id") or "").lower()


def usage_view(group, members, histories, end):
    # Apply the earliest participating board's cutoff once per UUID.
    starts = [start for start, _ in members if start is not None]
    start = min(starts, default=None)
    sessions = {}
    missing = set()
    models, buckets = {}, {}
    partial = len(starts) != len(members)
    width = max(1000, math.ceil((end - start) / 240)) if start is not None else 1000
    for since, projects in members:
        for item in projects:
            for uid in usage_ids(item):
                if uid not in histories or not histories[uid].samples:
                    missing.add(uid if SESSION_ID.fullmatch(uid) else (item["id"], uid))
                elif since is not None:
                    sessions[uid] = min(since, sessions.get(uid, since))
    for uid, since in sessions.items():
        history = histories[uid]
        partial |= history.partial
        for sample in history.samples:
            at, _, model, _ = sample
            if since <= at <= end:
                bucket = min(end, start + ((at - start) // width + 1) * width)
                buckets.setdefault(bucket, []).append(sample)
                models.setdefault(model, 0)
    points = []
    model_points = {model: [] for model in models}
    model_cost_points = {model: [] for model in models}
    priced, costs = Counter(), Counter()

    def record(at):
        points.append([at, sum(models.values())])
        for model, count in models.items():
            model_points[model].append(count)
            # Keep coverage with each subtotal so earlier samples can still be fully priced.
            model_cost_points[model].append([priced[model], costs.get(model)])

    if sessions:
        record(start)
        for at, increments in sorted(buckets.items()):
            # Preserve flat periods without interpolating usage throughout an idle gap.
            if at - points[-1][0] > width:
                record(at - width)
            for _, delta, model, cost in increments:
                models[model] += delta
                if cost is not None:
                    priced[model] += delta
                    costs[model] += cost
            record(at)
        if end > points[-1][0]:
            record(end)
    estimated = any(milliseconds(p.get("startedAt")) is None for _, rows in members for p in rows if p.get("owner") or p["id"] == "integration")
    return dict(group=group, start=start, end=end, points=points, models=models, modelPoints=model_points, missing=len(missing),
                modelCostPoints=model_cost_points, partial=bool(missing or partial), estimatedStart=estimated)


class Usage:
    """Collect on demand independently of normal board polling and deduplicate across boards."""

    def __init__(self):
        self.lock = Lock()
        self.histories = {}

    def clear(self):
        with self.lock:
            self.histories.clear()

    def session_history(self, uid):
        # A missing file affects only its own session, never the rest of the chart.
        try:
            path = session_path(uid)
            if path is not None:
                history = self.histories.get(uid) or TokenHistory()
                history.update(path)
                return history
        except OSError:
            pass
        return None

    def read(self, projects):
        with self.lock:
            groups, ids = {}, set()
            for item in projects:
                if item.get("mode") == "tracked":
                    continue
                group = item.get("group", "")
                groups.setdefault(group, []).append(item)
                ids.update(uid for uid in usage_ids(item) if SESSION_ID.fullmatch(uid))
            active = {uid: history for uid in ids if (history := self.session_history(uid)) is not None}
            self.histories = active
            end = int(time.time() * 1000)
            members = {}
            for group, rows in groups.items():
                owner = next((p for p in rows if p.get("owner") or p["id"] == "integration"), None)
                if owner is None:
                    raise ValueError("Missing integration owner")
                since = integration_start(owner, active.get((owner.get("thread") or "").lower()))
                members[group] = (since, rows)
            views = [usage_view("", list(members.values()), active, end)]
            views.extend(usage_view(group, [member], active, end) for group, member in members.items() if group)
            return {"views": views}


def owner_group(projects):
    owners = [p.get("thread") for p in projects if p["id"] == "integration" and p.get("mode") != "removed"]
    if len(owners) != 1 or not SESSION_ID.fullmatch(owners[0] or ""):
        raise ValueError("Each combined board needs its integration owner's thread UUID")
    return "board-" + owners[0].lower()


class Dashboard:
    """Share the same projections across listeners. Each source retains its own evidence and media."""

    def __init__(self, path, title=None, others=()):
        self.usage = Usage()
        self.sources = {}
        if not others:
            if title is not None:
                raise ValueError("--title requires --with-board")
            if not any(p["id"] == "integration" for p in read(path)):
                raise ValueError("Choose an Integration Desk board")
            self.sources[None] = (None, MetricProjection(path))
            return
        titles = set()
        for label, board in [(title, path), *others]:
            label = (label or "").strip()
            if not label or label.casefold() in titles:
                raise ValueError("Give the first board a --title and each board a distinct display name")
            titles.add(label.casefold())
            board = Path(board).resolve()
            group = owner_group(read(board))
            if group in self.sources:
                raise ValueError("Choose different integration owners")
            self.sources[group] = (label, MetricProjection(board))

    def read(self, force=False):
        if force:
            self.usage.clear()
        if None in self.sources:
            return self.sources[None][1].read(force)
        rows, times = [], []
        for group, (title, source) in self.sources.items():
            snapshot = source.read(force)
            if owner_group(snapshot["projects"]) != group:
                raise ValueError("Integration owner changed")
            if snapshot["metricsSyncedAt"]:
                times.append(snapshot["metricsSyncedAt"])
            for item in snapshot["projects"]:
                owner = item["id"] == "integration"
                rows.append(dict(item, id=group + ":" + item["id"], owner=owner, group=group,
                                 groupTitle=title, title=title if owner else item["title"]))
        return dict(projects=rows, metricsAvailable=bool(times), metricsSyncedAt=min(times, default=None))

    def media_path(self, name):
        # Recheck current membership even when the displayed snapshot is cached.
        for group, (_, source) in self.sources.items():
            board = source.board
            projects = read(board)
            if group and owner_group(projects) != group:
                continue
            if any((p["id"] == "integration" and p.get("projectIcon") == name and Path(name).suffix in ICONS)
                   or any(m["id"] == name for m in p.get("media", []))
                   for p in projects if p.get("mode") != "removed"):
                file = media_folder(board) / name
                if file.resolve() == file and file.is_file():
                    return file
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def media(self, name):
        if not re.fullmatch(r"[0-9a-f]{64}\.[a-z0-9]+", name):
            return self.send_error(404)
        mime = MEDIA.get(Path(name).suffix) or ICONS.get(Path(name).suffix)
        if not mime:
            return self.send_error(404)
        try:
            file = self.server.dashboard.media_path(name)
            if not file:
                return self.send_error(404)
            stream = file.open("rb")
        except (OSError, ValueError, KeyError, TypeError):
            return self.send_error(404)
        with stream:
            size = stream.seek(0, 2)
            start, end = 0, size - 1
            span = re.fullmatch(r"bytes=(\d{0,20})-(\d{0,20})", self.headers.get("Range", ""))
            if span and any(span.groups()):
                first, last = span.groups()
                if first:
                    start = int(first)
                    if last:
                        end = min(end, int(last))
                else:
                    start = max(0, size - int(last))
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            else:
                self.send_response(200)
            remaining = end - start + 1
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.headers_for_body(mime, remaining)
            stream.seek(start)
            try:
                while remaining:
                    chunk = stream.read(min(remaining, 256 * 1024))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            except ConnectionError:
                pass  # Browsers cancel pending reads when seeking or changing tabs.

    def do_GET(self):
        if self.headers.get("Host") not in self.server.hosts:
            return self.send_error(403)
        if self.server.owner and self.headers.get_all("Tailscale-User-Login") != [self.server.owner]:
            return self.send_error(403)
        if self.path.startswith("/media/"):
            return self.media(self.path[7:])
        if self.path in ("/api/board", "/api/board?sync=1", "/api/usage"):
            mime = "application/json"
            try:
                dashboard = self.server.dashboard
                data = dashboard.read(force=self.path.endswith("?sync=1"))
                if self.path == "/api/usage":
                    data = dashboard.usage.read(data["projects"])
                body = json.dumps(data).encode()
            except (OSError, ValueError, KeyError, TypeError):
                return self.send_error(503)
        elif self.path in FILES:
            filename, mime = FILES[self.path]
            body = (ASSETS / filename).read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.headers_for_body(mime + "; charset=utf-8", len(body))
        self.wfile.write(body)

    def headers_for_body(self, mime, length):
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        if mime == "image/svg+xml":
            # Also isolate custom artwork opened directly as a document.
            self.send_header("Content-Security-Policy", "sandbox; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        else:
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()


def listener(stack, dashboard, owner=None, port=0):
    server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1", port), Handler))
    server.dashboard = dashboard
    server.owner = owner
    server.hosts = {f"127.0.0.1:{server.server_port}"}
    return server


def tailscale_json(*args):
    data = json.loads(subprocess.check_output(["tailscale", *args, "--json"], timeout=10))
    return status_object(data)


def status_object(value):
    if not isinstance(value, dict):
        raise ValueError("Unexpected Tailscale status format")
    return value


def serve_port(config):
    # Never assume ports are free when the Serve configuration is unreadable.
    used = set()
    foreground = status_object(status_object(config).get("Foreground", {}))
    for entry in [config, *foreground.values()]:
        status_object(entry)
        for key in ("TCP", "Web", "AllowFunnel"):
            for host in status_object(entry.get(key, {})):
                port = host.rsplit(":", 1)[-1]
                if not port.isascii() or not port.isdigit():
                    raise ValueError("Unexpected Tailscale port")
                used.add(str(int(port)))
    for port in ("443", "8443", "9443", "10443"):
        if port not in used:
            return port
    raise ValueError("Dashboard HTTPS ports are already in use")


def private_link(stack, dashboard):
    status = tailscale_json("status")
    if status.get("BackendState") != "Running":
        raise ValueError("Connect Tailscale first")
    node = status_object(status["Self"])
    owner = status["User"][str(node["UserID"])]["LoginName"]
    domain = node["DNSName"]
    if not isinstance(domain, str) or not isinstance(owner, str):
        raise ValueError("Unexpected Tailscale identity")
    domain = domain.rstrip(".")
    if not owner or not domain or node.get("Tags"):
        raise ValueError("A user-owned device with MagicDNS is required")
    port = serve_port(tailscale_json("serve", "status"))
    # A separate loopback listener requires Serve identity even if the proxy rewrites Host.
    proxy = listener(stack, dashboard, owner)
    proxy.hosts.update({domain, domain + ":" + port})
    Thread(target=proxy.serve_forever, daemon=True).start()
    stack.callback(proxy.shutdown)
    target = f"http://127.0.0.1:{proxy.server_port}"
    process = stack.enter_context(subprocess.Popen(
        ["tailscale", "serve", "--https=" + port, target], stdin=subprocess.DEVNULL))
    stack.callback(process.terminate)


def update_integration_step(steps, index, status, note):
    """Keep integration milestones in order and reopen dependent milestones."""
    complete = ("passed", "reused")
    if status in (*complete, "running") and any(s["status"] not in complete for s in steps[:index]):
        raise ValueError("Complete earlier integration milestones first")
    previous = steps[index]["status"]
    if previous not in complete or status not in complete:
        for later in steps[index + 1:]:
            if later["status"] in (*complete, "running"):
                later.update(status="stale", note="Recheck after the earlier milestone")
    steps[index].update(status=status, note=note)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    init = commands.add_parser("init")
    serve = commands.add_parser("serve")
    serve.add_argument("--tailscale", action="store_true", help="Share privately with the PC owner's Tailscale account")
    serve.add_argument("--title", help="Display name for the first board in a combined view")
    serve.add_argument("--with-board", action="append", nargs=2, metavar=("TITLE", "PATH"),
                       help="Include another owner's board read-only (repeatable)")
    serve.add_argument("--port", type=int, default=0, help="Reuse a local port when reopening the dashboard")
    add = commands.add_parser("add")
    add.add_argument("key")
    add.add_argument("title")
    add.add_argument("--plan", action="store_true")
    add.add_argument("--thread", type=UUID)
    add.add_argument("--track", action="store_true", help="Monitor only")
    media = commands.add_parser("attach")
    media.add_argument("key")
    media.add_argument("file", type=Path)
    media.add_argument("--caption", required=True)
    media.add_argument("--revision", help="Exact capture SHA, omit for work in progress")
    link = commands.add_parser("reconcile", allow_abbrev=False,
                               help="Credit a verified combined run to a failed feature")
    link.add_argument("key")
    for field in ("revision", "candidate", "run-id", "scope"):
        link.add_argument("--" + field, required=True)
    link.add_argument("--confirm-coverage", action="store_true", required=True,
                      help="Attest exact feature inclusion and complete coverage including failed tests")
    update = commands.add_parser("update")
    update.add_argument("key")
    for command in (init, update):
        command.add_argument("--project", type=str.strip, help="Dashboard project name (integration owner only)")
        command.add_argument("--task", type=str.strip, help="Dashboard task name (default: Integration desk)")
        command.add_argument("--icon", metavar="FILE|merge|initials", help="Project logo, Merge or generated initials")
    for field in ("branch", "revision", "current", "blocker", "next", "event", "note"):
        update.add_argument("--" + field)
    update.add_argument("--thread", type=UUID)
    update.add_argument("--thread-status", choices=("running", "idle", "blocked", "completed", "failed", "unknown"))
    update.add_argument("--model")
    update.add_argument("--effort")
    update.add_argument("--mode", choices=("active", "tracked", "removed"))
    update.add_argument("--agents", action="store_true", help="Replace subagents from a JSON array on stdin")
    update.add_argument("--step", type=int, help="One-based milestone number")
    update.add_argument("--status", choices=STATES)
    update.add_argument("--run", type=Path, help="Verification run directory (e.g. runs/build-42)")
    args = parser.parse_args()
    path = args.board.resolve()
    if args.action == "init":
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            parser.error("Board already exists")
        owner = project("integration", "Combined integration", "integration")
        owner["projectName"] = args.project or installed_project_name()
        if args.task:
            owner["taskName"] = args.task
        set_icon(path, owner, args.icon, parser)
        owner["startedAt"] = owner["updated"]
        with path.open("x", encoding="utf-8") as out:
            json.dump([owner], out)
        return
    if args.action == "serve":
        if not 0 <= args.port <= 65535:
            parser.error("Choose a local port between 0 and 65535")
        try:
            dashboard = Dashboard(path, args.title, args.with_board)
        except (OSError, ValueError, TypeError, KeyError) as error:
            parser.error(str(error))
        with ExitStack() as stack:
            server = listener(stack, dashboard, port=args.port)
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                if args.tailscale:
                    try:
                        private_link(stack, dashboard)
                    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
                        print(f"Local dashboard only. Tailscale unavailable: {error}", flush=True)
                server.serve_forever()
            except KeyboardInterrupt:
                pass
        return
    projects = read(path)
    item = next((p for p in projects if p["id"] == args.key), None)
    if getattr(args, "thread", None) and any(p is not item and p["thread"] == str(args.thread) for p in projects):
        parser.error("Thread already registered. Update its existing entry.")
    if args.action == "add":
        if item or args.key == "overview" or not re.fullmatch("[a-z][a-z0-9-]*", args.key):
            parser.error("Choose a unique lowercase slug")
        item = project(args.key, args.title, "plan" if args.plan else "feature")
        if args.thread:
            item["thread"] = str(args.thread)
        if args.track:
            item["mode"] = "tracked"
            item["current"] = "Awaiting first observation"
        projects.append(item)
    elif not item:
        parser.error("Unknown project")
    elif args.action == "reconcile":
        reconcile(item, next(p for p in projects if p["id"] == "integration"), args, parser)
    elif args.action == "attach":
        if item.get("mode") == "removed":
            parser.error("Restore the thread before attaching captures")
        if args.revision is not None and not re.fullmatch("[0-9a-f]{40}", args.revision):
            parser.error("Use the full lowercase Git SHA")
        attach(path, item, args, parser)
    else:
        if args.project is not None or args.task is not None or args.icon is not None:
            if args.key != "integration":
                parser.error("Set dashboard names and icons with update integration")
            if args.project is not None:
                item["projectName"] = args.project or installed_project_name()
            if args.task is not None:
                item["taskName"] = args.task
        changed = ((args.revision and args.revision != item["revision"])
                   or (args.thread and str(args.thread) != item["thread"]))
        new_run = args.run and (not item["runs"] or str(args.run.resolve()) != item["runs"][0]["folder"])
        if changed or new_run:
            for affected in projects if args.key == "integration" else [item]:
                prior = affected.pop("useIntegration", None)
                if (not changed and args.key == "integration" and prior is True
                        and current_credit(latest(affected), latest(item), prior)):
                    affected["useIntegration"] = "release"
        if args.step == 3 or args.mode in ("tracked", "removed"):
            item.pop("useIntegration", None)
        if args.mode:
            if args.key == "integration":
                parser.error("The integration owner must remain active")
            item["mode"] = args.mode
        if args.revision is not None and not re.fullmatch("[0-9a-f]{40}", args.revision):
            parser.error("Use the full lowercase Git SHA")
        steps = item["objectives"][0]["steps"]
        if args.revision and item["revision"] and args.revision != item["revision"]:
            for step in steps:
                if step["status"] != "pending":
                    step.update(status="stale", note="Recheck against the new revision")
        if args.thread:
            if item["thread"] != str(args.thread):
                if item["thread"]:
                    item.pop("media", None)
                item.pop("agents", None)
                item.pop("agentsUpdated", None)
                for field in ("threadStatus", "threadStatusUpdated", "model", "effort", "modelUpdated", "effortUpdated"):
                    item.pop(field, None)
            item["thread"] = str(args.thread)
        if args.thread_status:
            item["threadStatus"] = args.thread_status
            item["threadStatusUpdated"] = now()
        if args.agents:
            item["agents"] = agent_snapshot(parser)
            item["agentsUpdated"] = now()
        for field in ("branch", "revision", "current", "blocker", "next", "model", "effort"):
            value = getattr(args, field)
            if value is not None:
                item[field] = value
                if field in ("model", "effort"):
                    item[field + "Updated"] = now()
        if args.step is not None or args.status or args.note:
            if not args.status or not args.step or not 1 <= args.step <= len(steps):
                parser.error(f"Specify --step 1..{len(steps)} and --status")
            if args.key == "integration":
                try:
                    update_integration_step(steps, args.step - 1, args.status, args.note or "")
                except ValueError as error:
                    parser.error(str(error))
            else:
                steps[args.step - 1].update(status=args.status, note=args.note or "")
        if args.run:
            folder = args.run.resolve()
            if not item["revision"] or not folder.is_dir() or not re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", folder.name):
                parser.error("Set --revision and supply an existing run directory with a simple ID (e.g. build-42)")
            item["runs"] = [dict(folder=str(folder), revision=item["revision"])] + [
                r for r in item["runs"] if r["folder"] != str(folder)][:5]
        if args.icon is not None:
            set_icon(path, item, args.icon, parser)
        elif args.project is not None and item.get("useInitials"):
            set_icon(path, item, "initials", parser)
        item["updated"] = now()
        if args.event:
            item["events"].insert(0, dict(at=item["updated"], text=args.event))
            del item["events"][50:]
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as temp:
        json.dump(projects, temp, indent=2)
    Path(temp.name).replace(path)


if __name__ == "__main__":
    main()
