"""Build a single Windows executable with the Map Studio source embedded."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def sources(root):
    sys.path[:0] = [str(root), str(root / "scripts/regions")]
    import johto_map_editor
    from scripts.windows import github_cli
    from map_studio_catalog import _story_labels

    # Load the two optional campaign catalogs so their Python dependencies
    # are included even when this build runs without an installed game.
    _story_labels(root, {"HOENN": [{}], "SINNOH": [{}]})
    files = {
        Path(johto_map_editor.__file__),
        Path(github_cli.__file__),
        root / "web/johto-map-editor.html",
        root / "site/public/data/regions.json",
        root / "data/regions/sinnoh-coverage.json",
    }
    for module in list(sys.modules.values()):
        filename = getattr(module, "__file__", None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if (path.suffix == ".py" and path.is_relative_to(root)
                and path.relative_to(root).parts[0] in {"scripts", "server"}
                and path != Path(__file__).resolve()):
            files.add(path)
    return sorted(files)


def build(output, root=ROOT):
    base = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET"
    candidates = [base / folder / "v4.0.30319/csc.exe" for folder in ("Framework64", "Framework")]
    compiler = next((path for path in candidates if path.is_file()), None)
    if compiler is None:
        raise FileNotFoundError("Compilador .NET Framework do Windows não encontrado.")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / "MapStudio.zip"
        with zipfile.ZipFile(archive, "w") as package:
            for path in sources(root):
                name = path.relative_to(root).as_posix()
                package.writestr(zipfile.ZipInfo(name), path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        subprocess.run([
            str(compiler), "/nologo", "/target:exe", "/platform:anycpu", "/optimize+", "/codepage:65001",
            f"/out:{output}", f"/resource:{archive},MapStudio.zip",
            "/r:System.Windows.Forms.dll", "/r:System.IO.Compression.dll",
            "/r:System.IO.Compression.FileSystem.dll", str(root / "scripts/windows/MapStudioLauncher.cs"),
        ], check=True)
    print(output.name, output.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/Blue-Map-Studio.exe")
    build(parser.parse_args().output)
