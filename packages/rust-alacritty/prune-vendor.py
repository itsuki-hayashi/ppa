"""Normalize Cargo vendor sources for the Debian source archive."""
import json
from pathlib import Path
import sys

vendor = Path(sys.argv[1])
for crate in sorted(vendor.iterdir()):
    checksums = crate / ".cargo-checksum.json"
    data = json.loads(checksums.read_text())
    removed = [
        name for name in data["files"]
        if Path(name).suffix.lower() in {".a", ".dll", ".exe", ".lib", ".wasm"}
    ]
    for name in removed:
        (crate / name).unlink()
        del data["files"][name]

    # dpkg-source removes *.orig backup files when unpacking orig components.
    has_original_manifest = "Cargo.toml.orig" in data["files"]
    if has_original_manifest:
        (crate / "Cargo.toml.orig").rename(crate / "Cargo.toml.upstream")
        data["files"]["Cargo.toml.upstream"] = data["files"].pop("Cargo.toml.orig")
    if removed or has_original_manifest:
        checksums.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")))
