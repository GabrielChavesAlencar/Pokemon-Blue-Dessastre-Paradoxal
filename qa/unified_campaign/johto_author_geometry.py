"""Prepare only the reviewed geometry from the author's pinned Johto 7z."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from qa.unified_campaign import johto_author_source as source

REVISION = "johto-author-geometry-v1"
MANIFEST = Path(__file__).with_name(REVISION + ".json")
ROOT = "Remastered Kanto Johto Map Pack"
MAP_IDS = tuple(range(79, 153))
DATA = {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata", *(f"Data/Map{n:03}.rxdata" for n in MAP_IDS)}
PNG = re.compile(r"Graphics/(?:Tilesets|Autotiles)/[A-Za-z0-9 ()_-]+\.png\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


def reviewed():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = m.get("members", {})
    if (m.get("schema") != 1 or m.get("archive_sha256") != source.SHA256 or
            m.get("archive_root") != ROOT or tuple(m.get("maps", ())) != MAP_IDS or
            m.get("scope") != "JOHTO_GEOMETRY_ONLY" or not isinstance(rows, dict) or
            not DATA <= rows.keys() or len(rows) != len({n.casefold() for n in rows}) or len(rows) != 90):
        raise source.SourceError("Inventário de geometria inválido.")
    for path, value in rows.items():
        if ((path not in DATA and not PNG.fullmatch(path)) or
                not isinstance(value, list) or len(value) != 2 or
                type(value[0]) is not int or not 0 < value[0] <= 2_000_000 or
                not isinstance(value[1], str) or not SHA.fullmatch(value[1])):
            raise source.SourceError("Membro inválido no inventário de geometria.")
    if sum(v[0] for v in rows.values()) != 3_013_720:
        raise source.SourceError("Tamanho do inventário de geometria mudou.")
    return rows


def checked_stream(raw, rows):
    """Each byte belongs to one ordered, already-pinned archive member."""
    if len(raw) != sum(v[0] for v in rows.values()):
        raise source.SourceError("Extração da geometria incompleta.")
    offset = 0
    parts = {}
    for path, (count, sha) in rows.items():
        chunk = raw[offset:offset+count]
        if hashlib.sha256(chunk).hexdigest() != sha:
            raise source.SourceError("Ordem ou conteúdo da geometria não confere.")
        parts[path] = chunk
        offset += count
    return parts


def tar_reader(archive, members):
    if os.name == "nt":
        base = os.environ.get("SystemRoot")
        program = Path(base) / "System32" / "tar.exe" if base else None
        if program is None or not program.is_file():
            raise source.SourceError("O Windows precisa do tar.exe do sistema com suporte 7z.")
    else:
        program = shutil.which("bsdtar")
        if not program:
            raise source.SourceError("O preparo local precisa do bsdtar com suporte 7z.")
    # Extract to stdout, never unpack relative paths or symlinks from the source.
    result = subprocess.run([str(program), "-xOf", str(archive), "--", *members],
                            capture_output=True, check=True, timeout=90)
    return result.stdout


def prepare(cache, read=tar_reader, fetch=source.download):
    cache = source.safe_cache(cache)
    output = cache / REVISION
    rows = reviewed()
    archive = source.acquire(cache, fetch)
    parts = checked_stream(read(archive, [ROOT+"/"+rel for rel in rows]), rows)
    output.mkdir()  # Exclusive claim, never update an existing project tree.
    try:
        for rel, raw in parts.items():
            p = output / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                f.write(raw)
        receipt = {"schema": 1, "revision": REVISION, "status": "GEOMETRY_ONLY_NOT_INSTALLABLE",
                   "archive_sha256": source.SHA256, "map_count": len(MAP_IDS),
                   "member_count": len(parts), "native_gameplay_verified": False,
                   "missing_source_art": ["Graphics/Autotiles/R49Water.png"]}
        with (output / "source-receipt.json").open("x", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2)
    except BaseException:
        shutil.rmtree(output)
        raise
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    args = p.parse_args()
    try:
        print(prepare(args.cache))
    except (source.SourceError, OSError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, source.SourceError) else
              "Não foi possível preparar a geometria em uma pasta nova; o jogo não foi alterado.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
