"""Read-only inventory. Hits need review; zero hits is not safety proof."""
from pathlib import Path
import re
import subprocess
import sys

PIN = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
PATTERNS = {
    "slot_literal": r'\b(?:Game|Save[0-9_]*)\.(?:rxdata|rvdata2?|sav)\b',
    "root_override": r'\b(?:System\.data_directory|SaveData\s*::\s*FILE_PATH|APPDATA|save_dir(?:ectory)?|getSaveFolder)\b',
    "save_calls": r'\b(?:Game\.save\b|SaveData\.(?:get_data_from_file|save_to_file|delete_file|read_from_file)\b|def\s+(?:self\.)?(?:auto_save|autosave|pbSave|save_game)\b)',
    "serialization": r'\b(?:Marshal\.(?:dump|load)|save_data\s*\(|load_data\s*\()',
    "fs_write": r'\bFile\.(?:write|binwrite|rename|delete|truncate|symlink|link|open)\s*\(',
}
COMPILED = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}


def main(root):
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if revision != PIN:
        raise ValueError("stock source revision changed")
    base = root / "Plugins"
    if not base.is_dir() or base.is_symlink():
        raise ValueError("stock plugin source absent")
    records = subprocess.check_output(["git", "-C", str(root), "ls-files", "-s", "-z", "--", "Plugins"])
    inspected = candidates = 0
    for item in records.split(b"\0"):
        if not item:
            continue
        meta, rel = item.split(b"\t", 1)
        path = root / rel.decode("utf-8")
        if path.suffix.lower() != ".rb":
            continue
        if meta.split()[0] not in (b"100644", b"100755") or not path.is_file() or path.resolve() != path:
            raise ValueError("unavailable or aliased tracked plugin")
        inspected += 1
        # Keep filename and first line numbers only, no source text or credentials.
        text = path.read_text(encoding="utf-8", errors="replace")
        found = {label: [str(i) for i, line in enumerate(text.splitlines(), 1)
                         if not line.lstrip().startswith("#") and pattern.search(line)]
                 for label, pattern in COMPILED.items()}
        if not any(found[label] for label in ("slot_literal", "root_override", "save_calls", "serialization")):
            continue
        candidates += 1
        summary = " ".join(f"{label}={','.join(lines[:12])}" for label, lines in found.items() if lines)
        print(rel.decode("utf-8"), summary)
    if inspected == 0:
        raise ValueError("no original Ruby plugins inspected")
    print(f"MAPID_M03_PLUGIN_AUDIT_INVENTORIED sources={inspected} review_candidates={candidates} native=false safe_attested=false")


if __name__ == "__main__":
    assert len(sys.argv) == 2
    main(Path(sys.argv[1]).resolve(strict=True))
