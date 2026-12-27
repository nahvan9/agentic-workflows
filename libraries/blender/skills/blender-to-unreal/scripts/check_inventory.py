"""Check declared outputs without running project code or reading package data."""

import argparse
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import stat


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON number {value}")


def read_json(path):
    try:
        return json.loads(
            path.read_text(encoding="utf-8-sig"),
            object_pairs_hook=unique_object,
            parse_int=Decimal,
            parse_float=Decimal,
            parse_constant=reject_constant,
        )
    except (ValueError, InvalidOperation, RecursionError) as error:
        raise ValueError(f"{path}: invalid JSON ({error})") from error


def same_json(left, right):
    # Python considers True equal to 1. JSON booleans and numbers are distinct.
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            same_json(value, right[key]) for key, value in left.items()
        )
    if isinstance(left, list):
        return len(left) == len(right) and all(
            same_json(a, b) for a, b in zip(left, right)
        )
    return left == right


def check_target(root, name):
    if not isinstance(name, str) or any(char in name for char in "\\:\0"):
        raise ValueError(f"invalid project-relative path {name!r}")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"invalid project-relative path {name!r}")

    path = root
    for index, part in enumerate(parts):
        # Directory entries preserve spelling even on case-insensitive volumes.
        with os.scandir(path) as entries:
            entry = next((item for item in entries if item.name == part), None)
            if entry is None:
                raise ValueError(f"missing or incorrectly cased path {name!r}")
            info = entry.stat(follow_symlinks=False)
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"link or reparse point in {name!r}")
        path = path / part
        if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"expected directory in {name!r}")
    if not stat.S_ISREG(info.st_mode) or not info.st_size:
        raise ValueError(f"expected nonempty regular file {name!r}")
    return path


def check_inventory(root, manifest):
    root = root.resolve(strict=True)
    data = read_json(manifest)
    if not isinstance(data, dict) or data.keys() - {"files", "json_pairs"}:
        raise ValueError("expected a manifest object with files and optional json_pairs")
    files = data.get("files")
    if not isinstance(files, list) or not files or not all(isinstance(f, str) for f in files):
        raise ValueError("files must be a nonempty array of paths")
    if len(set(files)) != len(files):
        raise ValueError("duplicate path in files")
    pairs = data.get("json_pairs", [])
    if not isinstance(pairs, list) or any(
        not isinstance(pair, list) or len(pair) != 2 for pair in pairs
    ):
        raise ValueError("json_pairs must be an array of [source, output] pairs")

    for name in files:
        check_target(root, name)
    for source, output in pairs:
        source_path = check_target(root, source)
        output_path = check_target(root, output)
        if not same_json(read_json(source_path), read_json(output_path)):
            raise ValueError(f"JSON mismatch between {source!r} and {output!r}")
    print(f"Checked {len(files)} files and {len(pairs)} JSON pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        check_inventory(args.root, args.manifest)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Inventory error: {error}\n")
