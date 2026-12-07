"""Validate a private Termux build before allowing its source-only work."""
import json
import os
from pathlib import Path
import re
import subprocess

HOME=re.compile(r"/data/(?:data|user/[0-9]+|user_de/[0-9]+)/com\.termux/files/home\Z")
SESSION=re.compile(r"session-[a-f0-9]{32}\Z")
REV=re.compile(r"[a-f0-9]{40}\Z")
ORIGIN="https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git"
LEASE=".blue-mapid-termux-workshop.json"
SCOPE="android-mapid-integrated-compile"


def require(ok,message):
    if not ok:
        raise ValueError(message)


def verified(root, tmp):
    home=Path.home().resolve(strict=True)
    require(HOME.fullmatch(str(home)),"oficina disponível somente no Termux privado")
    require(root.is_absolute() and tmp.is_absolute() and
            root.resolve(strict=True)==root and tmp.resolve(strict=True)==tmp,
            "caminho indireto da oficina")
    area=root.parent
    revision=area.parent.name
    require(area.parent.parent==home/'.cache/BlueMapID-Android-Integrado-build' and
            SESSION.fullmatch(area.name) and REV.fullmatch(revision) and
            root==area/'project' and tmp==area/'scratch' and
            area.stat().st_uid==os.getuid() and area.stat().st_mode & 0o077==0,
            "oficina não pertence à instalação MapID Android integrada")
    lease=area/LEASE
    require(lease.resolve(strict=True)==lease and lease.is_file() and lease.stat().st_size <= 1024,
            "arquivo de propriedade inválido")
    require(json.loads(lease.read_bytes())==dict(schema=1,channel=SCOPE,revision=revision,session=area.name),
            "revisão da oficina não confere")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],
                                       timeout=30,text=True).strip()
    require(git("rev-parse","--verify","HEAD")==revision and git("remote","get-url","origin")==ORIGIN,
            "origem ou código da oficina mudou")
    return revision
