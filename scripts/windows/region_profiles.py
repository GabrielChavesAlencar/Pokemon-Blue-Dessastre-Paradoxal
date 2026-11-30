"""Prepare the shared Windows game and optional, separate Kanto/Johto profiles."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
from audit import inventory, json_file, text
from audit_unova_a13_private_qa import jsonc
from johto_main_preview import PREVIEW_IDS, PROOF, sha, runtime_semantic_preview
from k04_corridor import published_destinations
from scripts.install_game import install


WORK = Path(".blue-work")
PROFILES = WORK / "region-profiles"
SOURCE_STAMP = WORK / "region-profile-revision.txt"
CHOICES = ("kanto", "johto")
JOHTO_ZIP = "Johto_Offline_Fase12_Auditoria_Integracao_Privado.zip"


def johto_owns_kanto_slot(game):
    receipt_path = game / PROOF
    if not receipt_path.is_file() or receipt_path.is_symlink():
        return False
    try:
        receipt = json_file(receipt_path)
        infos, files = inventory(game)
        hashes = receipt.get("file_hashes", {})
        legacy = game / "Data/blue-kanto-install.json"
        owned = set(json_file(legacy).get("maps", {}).values()) if legacy.is_file() else set()
        reserved = set(published_destinations().values()) - owned
        for mid in sorted(reserved & PREVIEW_IDS & infos.keys() & files.keys()):
            file = files[mid]
            label = text(infos[mid].attrs.get("@name"))
            if (label.startswith("[Johto preview] ") and not file.is_symlink()
                    and hashes.get(f"Data/{file.name}") == sha(file.read_bytes())):
                return runtime_semantic_preview(game) is not None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return False


def profile_root(project, region):
    target = project / PROFILES / region
    if region not in CHOICES or target.resolve() != target:
        raise ValueError("Caminho inválido para o perfil regional.")
    return target


def save_identity(target, region):
    suffix = hashlib.sha256(str(target).casefold().encode("utf-8")).hexdigest()[:16]
    return {"dataPathOrg": "Pokemon Blue Regioes", "dataPathApp": f"{region.title()}-{suffix}"}


def configure_game(target, region):
    game = target / "game"
    config_path = game / "mkxp.json"
    ini = game / "Game.ini"
    if any(path.resolve() != path for path in (game, config_path, ini, game / "Game.exe",
                                               *(game / name for name in ("Data", "PBS", "Plugins", "Graphics", "Audio", "Fonts")))):
        raise ValueError("O perfil regional usa caminhos redirecionados.")
    config = jsonc(config_path.read_text(encoding="utf-8-sig"))
    identity = save_identity(target, region)
    if any(key in config and config[key] != value for key, value in identity.items()):
        raise ValueError("O perfil regional já usa outro diretório de saves.")
    title = "Pokemon Blue - " + identity["dataPathApp"]
    original = ini.read_text(encoding="utf-8-sig")
    content, count = re.subn(r"(?im)^Title=.*$", "Title=" + title, original)
    if count != 1:
        raise ValueError("Game.ini sem título único para separar saves.")
    desired = {**identity, "windowTitle": title}
    if any(config.get(key) != value for key, value in desired.items()):
        config.update(desired)
        config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if original != content:
        ini.write_text(content, encoding="utf-8")


def sync_project(project, target):
    marker = project / WORK / "launcher-revision.txt"
    revision = marker.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Revisão do Blue-Story inválida para preparar o perfil regional.")
    stamp = target / SOURCE_STAMP
    if stamp.is_file() and stamp.read_text(encoding="ascii") == revision:
        return
    for component in ("assets", "data", "scripts", "server", "site/public/data"):
        shutil.copytree(project / component, target / component, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    (target / "site/assets").mkdir(parents=True, exist_ok=True)
    for name in ("fan-extras.tar.gz", "fan-pokemon.tar.gz"):
        shutil.copy2(project / "site/assets" / name, target / "site/assets" / name)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(revision, encoding="ascii")


def portable_python(target):
    current = Path(sys.executable)
    if not list(current.parent.glob("python*._pth")):
        return current
    runtime = target / "tools" / current.parent.name
    if not (runtime / current.name).is_file():
        shutil.copytree(current.parent, runtime, dirs_exist_ok=True)
    for pth in runtime.glob("python*._pth"):
        entries = [pth.stem + ".zip", ".", str(target), str(target / "server"), str(target / "scripts")]
        entries.extend(str(path) for path in sorted((target / "scripts").iterdir()) if path.is_dir())
        pth.write_text("\n".join(entries + ["import site", ""]), encoding="utf-8")
    return runtime / current.name


def seed_cache(project, target, region):
    paths = (Path("official-rules/essentials-v21.1.zip"), Path("official-rules/gen9-v3.3.3.rar"),
             Path("frlg-source/FRLG.rar") if region == "kanto" else Path(JOHTO_ZIP))
    for relative in paths:
        source, destination = project / WORK / relative, target / WORK / relative
        if source.is_file() and not source.is_symlink() and not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_suffix(destination.suffix + ".copying")
            shutil.copyfile(source, temporary)
            temporary.replace(destination)


def prepare_profile(project, region):
    target = profile_root(project, region)
    sync_project(project, target)
    seed_cache(project, target, region)
    python = portable_python(target)
    subprocess.run([str(python), "-B", str(target / "scripts/windows/region_profiles.py"),
                    "--local", region, "--managed", str(project)], cwd=target, check=True)


def prepare_local(project, managed, region):
    if profile_root(managed, region) != project:
        raise ValueError("A preparação local exige uma pasta de perfil do Blue-Story.")
    game = project / "game"
    if game.resolve() != game or any((game / name).resolve() != game / name for name in
                                     ("Data", "PBS", "Plugins", "Graphics", "Audio", "Fonts")):
        raise ValueError("A pasta do jogo do perfil está redirecionada.")
    if (game / "mkxp.json").is_file():
        configure_game(project, region)
    install(project, game, install_windows_editor=False, isolated_region=region)
    if region == "johto" and not json_file(project / WORK / "johto-main-install-status.json").get("ready"):
        raise ValueError("Johto exige o ZIP privado verificado para instalar sua prévia.")
    configure_game(project, region)


def prepare_shared(project):
    game = project / "game"
    separate = johto_owns_kanto_slot(game)
    if separate:
        print("[KANTO] Johto ocupa um ID reservado. A atualização de Kanto usa seu próprio perfil.", flush=True)
    install(project, game, install_windows_editor=False, separate_kanto=separate)
    if separate:
        status = project / WORK / "kanto-install-status.json"
        staged = status.with_suffix(".json.tmp")
        staged.write_text(json.dumps({"status": "separate_profile_required", "ready": False,
                                      "changed": False, "reason": "Um mapa de Johto ocupa o ID reservado."}),
                          encoding="utf-8")
        staged.replace(status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", choices=("shared", *CHOICES))
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--managed", type=Path)
    args = parser.parse_args()
    try:
        if args.local:
            if args.managed is None:
                raise ValueError("Informe a raiz gerenciada do Blue-Story.")
            prepare_local(ROOT, args.managed.resolve(), args.region)
        elif args.region == "shared":
            prepare_shared(ROOT)
        else:
            prepare_profile(ROOT, args.region)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print("[PERFIL] " + str(error), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
