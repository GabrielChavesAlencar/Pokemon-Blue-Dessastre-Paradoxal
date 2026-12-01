"""Prepare only the reviewed geometry from the author's pinned Johto 7z."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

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


PBS_CONNECTIONS = ROOT + "/PBS v16 - v21/map_connections.txt"


def whitelisted(members):
    allowed = {ROOT + "/" + name for name in reviewed()} | {PBS_CONNECTIONS}
    members = list(members)
    if (not members or any(not isinstance(p, str) or p not in allowed for p in members)
            or len(set(members)) != len(members)):
        raise source.SourceError("Seleção inválida para extração do 7z público de Johto.")
    return members


def run_extractor(args, backend):
    try:
        result = subprocess.run(args, capture_output=True, stdin=subprocess.DEVNULL,
                                check=False, timeout=90)
    except subprocess.TimeoutExpired as error:
        raise source.SourceError(f"{backend} não extraiu o 7z de Johto em 90 segundos.") from error
    except OSError as error:
        raise source.SourceError(f"Não foi possível iniciar {backend} para ler o 7z de Johto: {error}") from error
    if result.returncode != 0:
        # Do not print the downloader URL, the command line or a listing of all 90 files.
        diagnostic = result.stderr or (result.stdout if backend == "7-Zip" else b"")
        message = " ".join(diagnostic[-2500:].decode("utf-8", errors="replace").split())[:700]
        raise source.SourceError(f"{backend} não extraiu o 7z de Johto (código {result.returncode}). "
                                 + (message or "Verifique o suporte a 7z e os membros da revisão fixada."))
    return result.stdout


def exact_extracted_stream(root, members):
    # Audit the temporary filesystem before opening anything. Only known regular
    # files (not symlinks, junctions or hardlinks) and their parent dirs are allowed.
    paths = {Path(name): name for name in members}
    parents = {p for name in paths for p in name.parents if p != Path(".")}
    found = set()
    stack = [root]
    while stack:
        parent = stack.pop()
        source.safe_cache(parent)
        for path in parent.iterdir():
            rel = path.relative_to(root)
            info = path.lstat()
            if getattr(info, "st_file_attributes", 0) & 0x400:
                raise source.SourceError("Junção ou link na extração temporária do 7z.")
            if stat.S_ISDIR(info.st_mode) and rel in parents:
                stack.append(path)
            elif (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                  and rel in paths and 0 < info.st_size <= 2_000_000):
                # WindowsPath comparisons ignore case, so also check exact spelling.
                if rel.as_posix() != paths[rel]:
                    raise source.SourceError("Capitalização inesperada na seleção do 7z.")
                found.add(rel)
            else:
                raise source.SourceError("Arquivo não autorizado na extração temporária do 7z.")
    if found != set(paths):
        missing = next(name for name in paths if name not in found)
        raise source.SourceError("7-Zip não encontrou o membro exato: " + missing.as_posix())
    # Do not rely on the internal archive order or on output from -so.
    return b"".join((root / name).read_bytes() for name in members)


def sevenzip_reader(program, archive, members):
    members = whitelisted(members)
    pinned = source.cached(archive)
    with tempfile.TemporaryDirectory(prefix=".johto-7z-", dir=pinned.parent) as folder:
        work = Path(folder)
        output = work / "extract"
        output.mkdir()
        listing = work / "members.txt"
        listing.write_text("".join(str(Path(name)) + "\n" for name in members),
                           encoding="utf-8", newline="\n")
        # Absolute OS-native listfile path, all entries literal and case-sensitive.
        # x is full-path extraction; stdout is diagnostic only, never map data.
        run_extractor([str(program), "x", "-t7z", "-y", "-ssc", "-spd", "-scsUTF-8",
                       "-sccUTF-8", "-bsp0", "-bse2", f"-o{output}", str(pinned),
                       "@"+str(listing)], "7-Zip")
        return exact_extracted_stream(output, members)


def tar_reader(archive, members):
    """Compatibility entry point; Windows uses native 7-Zip, not System32 tar."""
    if os.name == "nt":
        base = os.environ.get("ProgramFiles")
        program = Path(base) / "7-Zip" / "7z.exe" if base else None
        if program is None or not program.is_file():
            raise source.SourceError("Windows precisa do 7-Zip em Program Files/7-Zip/7z.exe para ler esta revisão.")
        return sevenzip_reader(program, archive, members)
    selected = whitelisted(members)
    program = shutil.which("bsdtar")
    if not program:
        raise source.SourceError("O preparo local precisa do bsdtar com suporte 7z.")
    return run_extractor([program, "-xOf", str(source.cached(archive)), "--", *selected], "bsdtar")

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
