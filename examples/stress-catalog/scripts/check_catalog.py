from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess


CATALOG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = CATALOG_ROOT.parents[1]


def load_manifest() -> list[dict]:
    return json.loads((CATALOG_ROOT / "manifest.json").read_text())


def build_command(entry: dict, *, cassius2_bin: Path, out_root: Path) -> list[str]:
    page = (CATALOG_ROOT / entry["page"]).resolve()
    rules = (CATALOG_ROOT / entry["rules"]).resolve()
    out_dir = out_root / entry["id"]
    config = entry.get("check", {})

    command = [
        str(cassius2_bin),
        "check",
        page.as_uri(),
        "--rules",
        str(rules),
        "--out-dir",
        str(out_dir),
        "--wait-until",
        "load",
    ]
    if "width" in config:
        command.extend(["--width", str(config["width"])])
    else:
        command.extend(
            [
                "--from-width",
                str(config["from_width"]),
                "--to-width",
                str(config["to_width"]),
                "--step",
                str(config["step"]),
            ]
        )
    if "height" in config:
        command.extend(["--height", str(config["height"])])
    return command


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run cassius2 against the stress catalog.")
    parser.add_argument("--entry", action="append", default=[], help="Catalog entry id to run. Repeat to run multiple.")
    parser.add_argument(
        "--cassius2-bin",
        default=os.environ.get("CASSIUS2_BIN", str(REPO_ROOT / ".venv" / "bin" / "cassius2")),
        help="Path to the cassius2 executable.",
    )
    parser.add_argument(
        "--out-root",
        default=str(CATALOG_ROOT / "out"),
        help="Directory for per-entry output.",
    )
    args = parser.parse_args(argv)

    manifest = load_manifest()
    selected = set(args.entry or [])
    entries = [entry for entry in manifest if not selected or entry["id"] in selected]
    missing = selected - {entry["id"] for entry in manifest}
    if missing:
        parser.error(f"unknown entries: {', '.join(sorted(missing))}")

    cassius2_bin = Path(args.cassius2_bin)
    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    failures = 0
    for entry in entries:
        print(f"==> {entry['id']}: {entry['title']}")
        command = build_command(entry, cassius2_bin=cassius2_bin, out_root=out_root)
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            failures += 1

    if failures:
        print(f"\n{failures} catalog entries failed.")
        return 1
    print(f"\nAll {len(entries)} catalog entries passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
