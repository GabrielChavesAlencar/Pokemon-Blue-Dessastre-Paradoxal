"""Acquire original MapID Lab inputs in a fresh, isolated Windows checkout.

Does not install into a user's game, copy saves, or publish. The hosted entry
point is guarded separately: portable setup will call acquire_inputs directly.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import URLError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from qa.unified_campaign import johto_author_source as johto
from scripts.install_game import BASE_COMMIT, install
from scripts.mapid_windows.deployment import all_parents, plain

KALOS_REV="20205a1ef79766b783b72add9989741ad46c3888"
KALOS_ORIGIN="https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git"
DECADES_REV="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
JOHTO_SHA="0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
MARKER="MAPID_SETUP_OFFICIAL_INPUTS_ACQUIRED"


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def cmd(args, *, output=False, timeout=1200):
    return subprocess.run(list(map(str,args)),cwd=ROOT,check=True,timeout=timeout,
                          stdout=subprocess.PIPE if output else None,
                          encoding="utf8" if output else None).stdout


def exact_checkout(git, target, rev):
    plain(target)
    need(target.is_dir() and plain(target/".git").is_dir(), "Checkout não encontrado: "+target.name)
    got=cmd([git,"--no-replace-objects","-C",target,"rev-parse","--verify","HEAD"], output=True,timeout=30)
    need(got.strip()==rev, "Revisão não confere: "+target.name)


def acquire_inputs(tmp, seven, git, *, archive_cache=None):
    tmp=all_parents(Path(tmp).absolute())
    seven=all_parents(Path(seven).absolute())
    git=all_parents(Path(git).absolute())
    need(os.name=="nt" and tmp==tmp.resolve(strict=True) and tmp.is_dir() and
         seven.is_file() and git.is_file(), "Pasta Windows e ferramentas explícitas são obrigatórias.")
    path_git=shutil.which("git")
    need(path_git and Path(path_git).resolve()==git.resolve(),
         "O Git indicado precisa ser o primeiro no PATH isolado.")
    need(BASE_COMMIT==DECADES_REV and johto.SHA256==JOHTO_SHA,"As fontes fixadas mudaram.")
    game=ROOT/"game"
    work=ROOT/".blue-work"
    kalos=ROOT/"kalos-provenance"
    cache=archive_cache if archive_cache is not None else tmp/"blue-mapid-johto-cache"
    extracted=tmp/"blue-mapid-inert-johto"
    census=tmp/"blue-mapid-jr03.json"
    need(not any(os.path.lexists(p) for p in (game,work,extracted,census)) and
         (archive_cache is not None or not os.path.lexists(cache)),
         "A área de montagem já contém arquivos; nenhuma troca executada.")
    all_parents(cache).mkdir(exist_ok=archive_cache is not None)
    reused_johto = (cache / johto.CACHE_NAME).is_file()
    for attempt in range(3):
        try:
            archive=johto.acquire(cache)
            break
        except (URLError,TimeoutError):
            if attempt==2:
                raise RuntimeError("A fonte oficial de Johto não respondeu; nenhuma fonte substituta aceita.") from None
            time.sleep(5*(attempt+1))
    need(sha256(archive.read_bytes()).hexdigest()==JOHTO_SHA, "O SHA-256 do arquivo de Johto difere.")
    prefix="Remastered Kanto Johto Map Pack/Data"
    members=[prefix+"/MapInfos.rxdata",*(f"{prefix}/Map{n:03}.rxdata" for n in range(79,153))]
    cmd([seven,"x",archive,f"-o{extracted}",*members,"-y","-bd"],timeout=120)
    cmd([sys.executable,ROOT/"qa/mapid_lab/johto_lab_census.py",extracted/prefix.split("/")[0],
         archive,census],timeout=120)

    if not os.path.lexists(kalos):
        kalos.mkdir()
        cmd([git,"-C",kalos,"init","-q"],timeout=30)
        cmd([git,"-C",kalos,"remote","add","origin",KALOS_ORIGIN],timeout=30)
        cmd([git,"-C",kalos,"fetch","--depth=1","--no-tags","origin",KALOS_REV],timeout=300)
        cmd([git,"-C",kalos,"checkout","--detach",KALOS_REV],timeout=120)
    exact_checkout(git,kalos,KALOS_REV)
    install(ROOT,game,skip_kanto=True,install_windows_editor=False,isolated_region="kanto")
    exact_checkout(git,game,DECADES_REV)
    frlg_command = [sys.executable, ROOT / "scripts/regions/ensure_source.py"]
    reused_frlg = False
    if archive_cache is not None:
        expected = json.loads((ROOT / "data/regions/kanto-source.json").read_bytes())["sha256"]
        need(len(expected) == 64 and all(char in "0123456789abcdef" for char in expected),
             "Pin de FRLG inválido.")
        frlg_archive = plain(archive_cache / f"frlg-{expected}.rar")
        reused_frlg = frlg_archive.is_file()
        frlg_command.extend(("--mapid-cache-archive", frlg_archive))
    cmd(frlg_command)
    if archive_cache is not None:
        print(f"MAPID_SETUP_PINNED_ARCHIVE_CACHE johto={int(reused_johto)} frlg={int(reused_frlg)}", flush=True)
    frlg=work/"frlg-source/Essentials FRLG"
    need(all_parents(frlg).is_dir() and census.is_file(),"Faltam arquivos validados das fontes.")
    print(MARKER,"decades=1 johto=1 frlg=1 kalos=1 game_installed=0",flush=True)
    return archive


def hosted(tmp, seven):
    need(os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True),
         "Este comando é exclusivo do workflow de laboratório.")
    git=shutil.which("git")
    need(git,"Git não encontrado.")
    acquire_inputs(tmp, seven, Path(git))


if __name__=="__main__":
    hosted(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
