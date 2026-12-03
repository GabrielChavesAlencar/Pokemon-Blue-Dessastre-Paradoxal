"""Prepare the hash-pinned editable FRLG map source for Kanto test mode.

Runs ONLY after a user chose Testar Kanto or its standalone BAT. Never alters
Decades game/, save slots or a pre-existing edited source directory.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from audit import KANTO, ROOT, json_file

# Same original author-hosted download and SHA256 used by kanto-pilot-check.yml.
SOURCE_URL = (
    "https://drive.usercontent.google.com/download"
    "?id=1dsqD8lEJCz-lioEruRqQycWJLCUVxVtI&export=download&confirm=t"
)
# Official Google Drive file, same author-provided ID. Either endpoint must
# produce bytes matching the pinned SHA256; HTML/permission pages are rejected.
SOURCE_FALLBACK = (
    "https://drive.google.com/uc?export=download"
    "&id=1dsqD8lEJCz-lioEruRqQycWJLCUVxVtI&confirm=t"
)
RELATIVE_SOURCE = Path(".blue-work/frlg-source/Essentials FRLG")
RELATIVE_ARCHIVE = Path(".blue-work/frlg-source/FRLG.rar")
MAX_DOWNLOAD = 2 * 1024 * 1024 * 1024
ALLOWED = (
    re.compile(r"^Essentials FRLG/Data/(?:Map[0-9]+|MapInfos|Tilesets|System)\.rxdata$"),
    re.compile(r"^Essentials FRLG/PBS/(?:encounters|trainers|map_connections|map_metadata)\.txt$"),
    re.compile(r"^Essentials FRLG/Graphics/(?:Characters|Tilesets|Autotiles)/[^/]+\.png$"),
)
ATLAS_PBS = re.compile(r"^Essentials FRLG/PBS/(?:town_map|townmap)(?:_[^/]+)?\.txt$", re.I)
ATLAS_ART = re.compile(r"^Essentials FRLG/Graphics/UI/Town Map/Kanto\.png$")
REQUIRED = (
    "Data/MapInfos.rxdata", "Data/Tilesets.rxdata", "Data/System.rxdata",
    "Data/Map005.rxdata", "Data/Map032.rxdata", "Data/Map036.rxdata",
    "Data/Map037.rxdata", "Data/Map038.rxdata", "Data/Map039.rxdata",
    "Data/Map042.rxdata",
    "PBS/encounters.txt", "PBS/trainers.txt", "PBS/map_connections.txt",
    "PBS/map_metadata.txt",
)


def complete(source: Path) -> bool:
    return source.is_dir() and all((source / name).is_file() for name in REQUIRED)


def atlas_member(name: str) -> bool:
    return bool(ATLAS_PBS.fullmatch(name) or ATLAS_ART.fullmatch(name))


def atlas_ready(source: Path) -> bool:
    if not source.is_dir():
        return False
    files = ["Essentials FRLG/" + path.relative_to(source).as_posix()
             for path in source.rglob("*") if path.is_file() and not path.is_symlink()]
    return any(ATLAS_PBS.fullmatch(name) for name in files) and any(
        ATLAS_ART.fullmatch(name) for name in files)


def add_atlas_files(source: Path, extracted: Path, names: list[str]) -> None:
    """Populate only missing atlas files from verified archive; never overwrite."""
    pending = []
    for name in names:
        relative = Path(name).relative_to("Essentials FRLG")
        incoming = extracted / relative
        target = source / relative
        if (incoming.is_symlink() or not incoming.is_file() or
                not incoming.resolve().is_relative_to(extracted.resolve()) or
                target.is_symlink() or not target.resolve().is_relative_to(source.resolve())):
            raise RuntimeError("Caminho de atlas inseguro: " + name)
        if target.exists():
            if not target.is_file() or sha256(target) != sha256(incoming):
                raise RuntimeError("Atlas local diverge da fonte fixada; preservado: " + name)
        else:
            pending.append((incoming, target))
    created = []
    try:
        for incoming, target in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                created.append(target)
                with incoming.open("rb") as data:
                    shutil.copyfileobj(data, output)
    except BaseException:
        for target in reversed(created):
            target.unlink(missing_ok=True)
        raise


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_pinned(url: str, archive: Path, expected: str) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    if archive.is_file():
        if sha256(archive) == expected:
            print("[OK] Pacote FRLG previamente baixado e verificado.")
            return
        raise RuntimeError("Existe FRLG.rar com hash diferente. Nenhum arquivo foi substituído.")

    part = archive.with_name(archive.name + ".part")
    if part.exists():
        raise RuntimeError("Download FRLG parcial encontrado. Confira .blue-work/frlg-source/FRLG.rar.part.")
    print("[KANTO] Baixando a fonte FRLG do autor original; pode exigir internet.", flush=True)
    digest = hashlib.sha256()
    size = 0
    try:
        request = Request(url, headers={"User-Agent": "PokemonBlueKantoTest/1.0"})
        with urlopen(request, timeout=120) as response, part.open("xb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_DOWNLOAD:
                    raise RuntimeError("Fonte FRLG excedeu o limite máximo de tamanho.")
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != expected:
            raise RuntimeError("O hash da fonte FRLG não confere com o manifesto fixado; download recusado.")
        os.replace(part, archive)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    print("[OK] Fonte FRLG verificada por SHA-256.", flush=True)


def selected_members(listing: str) -> list[str]:
    # Only the project's known data, PBS and graphics; never executables,
    # scripts, absolute paths, traversals, links to another top-level folder.
    names = []
    seen = set()
    for raw in listing.splitlines():
        item = raw.replace("\\", "/").rstrip("\r")
        if item in seen:
            raise RuntimeError("Entrada duplicada no pacote FRLG: " + item)
        if item.startswith("/") or ".." in item.split("/") or "\x00" in item:
            raise RuntimeError("Caminho inseguro no pacote FRLG.")
        if any(pattern.fullmatch(item) for pattern in ALLOWED) or atlas_member(item):
            seen.add(item)
            names.append(item)
    if len(names) < 200:
        raise RuntimeError("Arquivo FRLG não contém os mapas e gráficos esperados.")
    for name in REQUIRED:
        if "Essentials FRLG/" + name not in seen:
            raise RuntimeError("Falta arquivo obrigatório na fonte FRLG: " + name)
    if not any(ATLAS_PBS.fullmatch(name) for name in names) or not any(
            ATLAS_ART.fullmatch(name) for name in names):
        raise RuntimeError("Fonte FRLG sem PBS ou imagem de atlas; candidatos: " +
                           repr([name for name in listing.splitlines()
                                 if "town" in name.lower() or "region" in name.lower()][:60]))
    return names


def find_tar() -> str:
    """Require libarchive's RAR reader; GNU tar cannot open the pinned input."""
    candidates = [shutil.which("bsdtar"), shutil.which("tar")]
    windows = os.environ.get("SystemRoot")
    if windows:
        candidates.append(str(Path(windows)/"System32/tar.exe"))
    candidates.extend(str(path) for path in (ROOT/"tools").glob("git-*/usr/bin/tar.exe")
                      if path.is_file())
    for candidate in dict.fromkeys(path for path in candidates if path):
        try:
            probe=subprocess.run([candidate,"--version"],text=True,capture_output=True,
                                 check=True,timeout=5)
        except (OSError,subprocess.SubprocessError):
            continue
        output=(probe.stdout+"\n"+probe.stderr).lower()
        if "bsdtar" in output and "libarchive" in output:
            return candidate
    raise RuntimeError("Extrator RAR indisponível: no Termux use o bsdtar (libarchive), não GNU tar.")


def cached_download(url: str, archive: Path, expected: str) -> None:
    # A killed installer leaves only a private partial. The pin-named file
    # appears atomically after verification, even across concurrent attempts.
    if not archive.exists():
        with tempfile.TemporaryDirectory(prefix=".frlg-download-", dir=archive.parent) as tmp:
            staged = Path(tmp) / archive.name
            download_pinned(url, staged, expected)
            try:
                os.link(staged, archive)
            except FileExistsError:
                pass
    download_pinned(url, archive, expected)


def prepare(root: Path = ROOT, url: str = SOURCE_URL, *, archive_path: Path | None = None) -> Path:
    manifest = json_file(KANTO)
    expected = manifest["sha256"].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise RuntimeError("Hash da fonte FRLG inválido no manifesto.")
    source = (root / RELATIVE_SOURCE).resolve()
    archive = archive_path if archive_path is not None else (root / RELATIVE_ARCHIVE).resolve()
    if archive_path is not None:
        from scripts.mapid_windows.deployment import all_parents
        all_parents(archive)
        if archive.name != f"frlg-{expected}.rar" or not archive.parent.is_dir():
            raise RuntimeError("Caminho inesperado para o cache verificado de FRLG.")
    cached = complete(source)
    if cached and atlas_ready(source):
        print("[OK] Fonte editável FRLG já preparada para o teste de Kanto.", flush=True)
        return source
    if source.exists() and not cached:
        raise RuntimeError("Fonte FRLG já existe mas está incompleta. Não vou sobrescrever alterações locais.")

    errors = []
    # A cached source always wins above. When downloading for the first time,
    # Google can serve an HTML permission page from one endpoint, so try its
    # other official URL for the identical file ID. SHA256 is non-negotiable.
    candidates = (url, SOURCE_FALLBACK) if url == SOURCE_URL else (url,)
    for candidate in candidates:
        try:
            if archive_path is None:
                download_pinned(candidate, archive, expected)
            else:
                cached_download(candidate, archive, expected)
            break
        except (OSError, RuntimeError, ValueError) as error:
            errors.append(str(error))
            if candidate != candidates[-1]:
                print("[KANTO] O primeiro endpoint FRLG falhou. Tentando o "
                      "endpoint alternativo do mesmo arquivo verificado.", flush=True)
    else:
        raise RuntimeError("Fonte FRLG indisponivel nos endpoints oficiais: "
                           + " | ".join(errors))
    tar = find_tar()
    listing = subprocess.run([tar, "-tf", str(archive)], text=True,
                             encoding="utf-8", errors="replace", capture_output=True, check=True)
    names = selected_members(listing.stdout)
    if cached:
        names = [name for name in names if atlas_member(name)]
    print("KANTO_K02C_ATLAS_ARCHIVE_MEMBERS:" + repr([name for name in names if atlas_member(name)]), flush=True)
    source.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".frlg-stage-", dir=source.parent) as temporary:
        stage = Path(temporary)
        members = stage / "members.txt"
        members.write_text("\n".join(names) + "\n", encoding="utf-8")
        subprocess.run([tar, "-xf", str(archive), "-C", str(stage), "-T", str(members)],
                       check=True, capture_output=True)
        extracted = stage / "Essentials FRLG"
        if (not cached and not complete(extracted)) or not atlas_ready(extracted):
            raise RuntimeError("A extração da fonte FRLG não contém todos os arquivos exigidos.")
        for entry in extracted.rglob("*"):
            if entry.is_symlink() or not entry.resolve().is_relative_to(extracted.resolve()):
                raise RuntimeError("A extração encontrou um caminho externo ou link simbólico.")
        if cached:
            add_atlas_files(source, extracted, names)
        else:
            if source.exists():
                raise RuntimeError("A fonte FRLG apareceu durante a preparação. Não vou sobrescrevê-la.")
            extracted.rename(source)
    print("[OK] Fonte FRLG preparada sem modificar o jogo ou os saves do Decades.", flush=True)
    return source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapid-cache-archive", type=Path)
    args = parser.parse_args()
    try:
        if args.mapid_cache_archive is not None:
            sys.path.insert(0, str(ROOT))
        prepare(archive_path=args.mapid_cache_archive)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print("[ERRO] Fonte de Kanto:", error, file=sys.stderr)
        print("[AJUDA] Ver docs/KANTO_TESTE_EXPERIMENTAL.md.", file=sys.stderr)
        raise SystemExit(2)
