"""Collect crate licensing metadata and the notices distributed with each crate."""
from pathlib import Path
import tomllib

notice_prefixes = ("license", "licence", "copying", "copyright", "notice", "unlicense")
for crate in sorted(Path("vendor").iterdir()):
    manifest = crate / "Cargo.toml"
    metadata = tomllib.loads(manifest.read_text(encoding="utf-8"))["package"]
    print(f'{metadata["name"]} {metadata["version"]}')
    print(f'License: {metadata.get("license", "See license file")}')
    if authors := metadata.get("authors"):
        print(f'Authors: {", ".join(authors)}')
    notices = {
        path for path in crate.iterdir()
        if path.is_file() and path.name.lower().startswith(notice_prefixes)
    }
    if license_file := metadata.get("license-file"):
        notices.add(crate / license_file)
    for path in sorted(notices):
        print(f"\n--- {path.relative_to(crate)} ---")
        print(path.read_text(encoding="utf-8", errors="replace"))
    print()
