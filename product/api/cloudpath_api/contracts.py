"""Export the contract models as JSON Schema for the frontend repository.

The pydantic models in `cloudpath_api.models` are the source of truth. This
script writes `product/contracts/schemas/<Model>.json`, which the separately
deployed frontend consumes. `tests/test_contracts.py` fails when the checked-in
schemas drift, so the boundary cannot silently diverge across the two repos.

    uv run cloudpath-contracts --check    # verify, used by CI and pnpm smoke
    uv run cloudpath-contracts --write    # regenerate after a model change
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cloudpath_api.config import SCHEMAS_DIR
from cloudpath_api.models import CONTRACT_MODELS

_HEADER = {
    "$comment": (
        "Generated from cloudpath_api.models by `uv run cloudpath-contracts --write`. "
        "Do not edit by hand."
    )
}


def render_schemas() -> dict[str, str]:
    """Return the expected file contents keyed by file name."""
    rendered: dict[str, str] = {}
    for name, model in sorted(CONTRACT_MODELS.items()):
        schema = model.model_json_schema(by_alias=True, mode="serialization")
        schema = {**_HEADER, **schema}
        rendered[f"{name}.json"] = json.dumps(schema, indent=2, sort_keys=True) + "\n"
    return rendered


def write_schemas(target: Path = SCHEMAS_DIR) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    expected = render_schemas()
    written: list[Path] = []
    for file_name, content in expected.items():
        path = target / file_name
        path.write_text(content, encoding="utf-8")
        written.append(path)
    for stale in sorted(target.glob("*.json")):
        if stale.name not in expected:
            stale.unlink()
    return written


def diff_schemas(target: Path = SCHEMAS_DIR) -> list[str]:
    """Return human-readable drift descriptions; empty means in sync."""
    expected = render_schemas()
    problems: list[str] = []
    for file_name, content in expected.items():
        path = target / file_name
        if not path.exists():
            problems.append(f"missing {path.name}")
        elif path.read_text(encoding="utf-8") != content:
            problems.append(f"stale {path.name}")
    if target.exists():
        for extra in sorted(target.glob("*.json")):
            if extra.name not in expected:
                problems.append(f"unexpected {extra.name}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export CloudPath JSON Schemas.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="regenerate the schemas")
    group.add_argument("--check", action="store_true", help="fail if schemas drifted")
    args = parser.parse_args(argv)

    if args.write:
        written = write_schemas()
        print(f"Contracts: wrote {len(written)} schema(s) to {SCHEMAS_DIR}")
        return 0

    problems = diff_schemas()
    if problems:
        print("Contracts out of sync:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        print("Run `uv run cloudpath-contracts --write`.", file=sys.stderr)
        return 1
    print(f"Contracts: PASS ({len(CONTRACT_MODELS)} schemas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
