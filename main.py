"""Entrypoint for make.fun news-image-20261205 bounty.

Writes the pre-rendered deterministic 1024x1024 world news front page PNG
to /output/entry.png (or the path passed via argv[1] / OUTPUT_PATH) using
only the Python 3.13 standard library.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576


def resolve_output_path() -> Path:
    """Return the destination output path from CLI arg, env var, or default."""
    if len(sys.argv) > 1 and sys.argv[1].strip():
        return Path(sys.argv[1].strip())
    env_out = os.environ.get("OUTPUT_PATH", "").strip()
    if env_out:
        return Path(env_out)
    return Path("/output/entry.png")


def main() -> int:
    """Copy the bundled front-page PNG deterministically to the output path."""
    repo_root = Path(__file__).resolve().parent
    asset_path = repo_root / "assets" / "news-2026-12-05.png"
    if not asset_path.is_file():
        raise FileNotFoundError(f"Missing bundled asset: {asset_path}")

    data = asset_path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Bundled asset is not a valid PNG")
    if len(data) > MAX_BYTES:
        raise ValueError(f"Asset exceeds 1 MiB limit: {len(data)} bytes")

    output_path = resolve_output_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(asset_path, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
