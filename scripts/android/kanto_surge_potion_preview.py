"""Opt-in Kanto test update: two pinned changes only; not an Android release."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import zlib

BASES = {
    106: "71845b8dd1bc4040ba4b11470e0e69c18d501422",
    113: "f16709dc4d4af8638933a2e93aa8e89ecafd8dd2",
}
MODE = "pinned-world-sources"
MARKER = "Data/blue-update.json"
ECONOMY = "Plugins/ZZZZ Blue Story and Presentation/Economy.rb"
PORTRAIT = "Graphics/Trainers/BLUE_KANTO_LEADER_SURGE.png"
OLD_PORTRAIT = "Graphics/Trainers/ENGINEER.png"
NEW_PORTRAIT = "Graphics/Trainers/LEADER_Surge.png"
PBS = "PBS/trainer_types_kanto.txt"
TRAINER_TYPES = "Data/trainer_types.dat"
KEY = "BLUE_KANTO_LEADER_SURGE"
HOTFIX = "kanto-surge-potion-v1"
SURGE_FIX = "8da57af63c6ae48fc19498faf22ab8d682748acd"
POTION_FIX = "7db526767636ab2d53ccfb5ca0e2282e648c38a0"
OLD_ECONOMY_SHA = "2b801ce10c8bfe3f8e3e2da0e55c442c67ee95feb51daf81455a1a133d1621f6"
NEW_ECONOMY_SHA = "876161ea569d989af7e186d49474cf9af41a891028af8a427d7d3ebcfb44ac0b"
OLD_PORTRAIT_SHA = "fe500ea95bf46f6eb9d2c285f83047dc2e5aeb91ede16359f2b6342e9c38092a"
NEW_PORTRAIT_SHA = "6247c37d5ea0f64d74bd857af01680ee00d939baf94c88f8824888446cc8c2fe"
POTION = b"""
# Decades changes the ordinary field Potion to 60 HP, while its battle
# handler still restores 20. Override only this field item; the aliases
# registered by the base keep their own handlers and amounts.
ItemHandlers::UseOnPokemon.add(:POTION, proc { |_item, _qty, pkmn, scene|
  next pbHPItem(pkmn, 20, scene)
})
"""
OLD_NAME = b"Engineer"
NEW_NAME = b"Gym Leader"


def official_import(game):
    file = game / MARKER
    if file.resolve() != file or not file.is_file() or file.stat().st_size > 32_000_000:
        raise ValueError("Instalação Android pelas fontes não encontrada ou suspeita.")
    marker = json.loads(file.read_bytes())
    stamp = marker.get("source_update")
    if not isinstance(stamp, dict):
        raise ValueError("Instalação Android pelas fontes não encontrada.")
    revision = BASES.get(stamp.get("release"))
    if (not revision or marker.get("revision") != revision or stamp.get("recipe_revision") != revision
            or stamp.get("mode") != MODE or marker.get("schema") != 1 or marker.get("channel") != "multiregion"):
        raise ValueError("Prévia disponível apenas para as versões Android 106 e 113 já instaladas.")
    identity = hashlib.sha256(str(game).encode("utf8")).hexdigest()[:24]
    cache_parent = Path.home() / ".cache/pokemon-blue-android/fontes" / identity
    # A release already verified by the launcher is required. No fetching a
    # donor, dynamic import from an unverified directory, or full clone here.
    recipe = (cache_parent / revision).resolve()
    if recipe != cache_parent.resolve() / revision or not recipe.is_dir() or not (recipe / ".git").is_dir():
        raise ValueError("Receita oficial da versão instalada ausente do cache local.")
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=recipe, env=env, timeout=20).strip()
    remote = b"https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git"
    if (git("rev-parse", "HEAD") != revision.encode() or git("remote", "get-url", "origin") != remote
            or git("status", "--porcelain", "--untracked-files=all", "--", "scripts", "server")):
        raise ValueError("O cache local não é a revisão oficial limpa da instalação.")
    sys.path[:0] = [str(recipe), str(recipe / "scripts/regions")]
    from scripts.android import world_source_fast as fast, source_update as journal
    from server import ruby_marshal as marshal
    return fast, journal, marshal


def splice_string(marshal, reader, raw, value, replacement):
    span = reader.spans.get(id(value))
    if span is None or reader.links[span[0]]:
        raise ValueError("Campo nativo compartilhado ou sem posição verificável.")
    _, start, end = span
    if raw[start:start+1] != b'"':
        raise ValueError("Campo de texto inesperado no arquivo nativo.")
    return raw[:start+1] + marshal.integer(len(replacement)) + replacement + raw[end:]


def pbs_change(raw, old, new):
    sections = list(re.finditer(rb"(?m)^\[([^\]\r\n]+)\][ \t]*\r?$", raw))
    hits = [i for i, m in enumerate(sections) if m[1] == KEY.encode()]
    if len(hits) != 1:
        raise ValueError("Não foi possível localizar o único tipo de treinador do Surge.")
    i = hits[0]
    start, end = sections[i].end(), sections[i+1].start() if i+1 < len(sections) else len(raw)
    block = raw[start:end]
    records = [(m[1], m[2].strip()) for m in re.finditer(rb"(?m)^([A-Za-z]+)\s*=([^\r\n]+)", block)]
    if records != [(b"Name", old), (b"Gender", b"Male"), (b"BaseMoney", b"48")]:
        raise ValueError("A classe do Surge não tem o perfil antigo auditado; sem alteração.")
    found = list(re.finditer(rb"(?m)^Name[ \t]*=[ \t]*(" + re.escape(old) + rb")[ \t]*\r?$", block))
    if len(found) != 1:
        raise ValueError("Linha da classe do Surge não reconhecida.")
    a, b = found[0].span(1)
    return raw[:start+a] + new + raw[start+b:]


def trainer_types_change(fast, marshal, raw, old, new):
    reader = fast.CacheReader(raw)
    try:
        table = reader.read()
    except (IndexError, KeyError, TypeError, OverflowError, RecursionError) as err:
        raise ValueError("Catálogo nativo de classes inválido.") from err
    if reader.i != len(raw) or not isinstance(table, dict):
        raise ValueError("Catálogo nativo de classes inesperado.")
    record = table.get(KEY)
    if not isinstance(record, marshal.RubyObject) or record.name != "GameData::TrainerType":
        raise ValueError("Classe nativa do Surge ausente.")
    attrs = record.attrs
    if (attrs.get("@id") != KEY or attrs.get("@real_name") != old or attrs.get("@gender") != 0
            or attrs.get("@base_money") != 48 or attrs.get("@pbs_file_suffix") not in (b"kanto", b"", None)):
        raise ValueError("Perfil nativo do Surge difere do original registrado.")
    patched = splice_string(marshal, reader, raw, attrs["@real_name"], new)
    attrs["@real_name"] = new
    if marshal.loads(patched) != table:
        raise ValueError("A mudança de classe afetaria outros dados nativos.")
    return patched


def replace_economy(fast, marshal, raw, old, new):
    reader, table = fast.cache_table(raw)
    filename = b"Economy.rb"
    group = b"Blue Battle Presentation and Story"
    code = fast.unique_script(table, filename, group)
    if fast.normalize(fast.inflate(code)) != fast.normalize(old):
        raise ValueError("Economy.rb difere da versão compilada instalada.")
    patched = splice_string(marshal, reader, raw, code, zlib.compress(new))
    _, after = fast.cache_table(patched)
    if (fast.inflate(fast.unique_script(after, filename, group)) != new or
            [entry for entry in after if entry[1] != filename] != [entry for entry in table if entry[1] != filename]):
        raise ValueError("Outro plugin compilado foi alterado.")
    return patched


def fingerprint(fast, game, info, replacement):
    mutable, immutable = info["files"], info.get("immutable", {})
    if not isinstance(immutable, dict):
        raise ValueError("Inventário imutável inválido.")
    old, new = hashlib.sha256(), hashlib.sha256()
    plugin_dir = game / "Plugins"
    if plugin_dir.resolve() != plugin_dir or not plugin_dir.is_dir():
        raise ValueError("Diretório de plugins inválido.")
    names = set()
    for f in sorted(plugin_dir.rglob("*")):
        if f.is_symlink():
            raise ValueError("Diretório de plugins contém caminho indireto.")
        if not f.is_file() or f.suffix.lower() not in (".rb", ".txt"):
            continue
        name = f.relative_to(game).as_posix()
        if (name in mutable) == (name in immutable):
            raise ValueError("Fonte de plugin não confirmada: " + name)
        names.add(name)
        raw = fast.installed_file(game, mutable if name in mutable else immutable, name)
        old.update(name.encode() + fast.normalize(raw))
        new.update(name.encode() + fast.normalize(replacement if name == ECONOMY else raw))
    expected = {k for k in mutable.keys() | immutable.keys()
                if k.startswith("Plugins/") and Path(k).suffix.lower() in (".rb", ".txt")}
    if names != expected or ECONOMY not in names:
        raise ValueError("Inventário de fontes de plugins incompleto.")
    return old.hexdigest(), new.hexdigest()


def preview(game, fast, journal, marshal, *, apply=False, undo=False):
    game = game.absolute()
    if game != game.resolve() or not (game / "Game.exe").is_file():
        raise ValueError("Aponte a pasta direta da instalação Android, não a de compilação.")
    if any((game / rel).exists() or (game / rel).is_symlink() for rel in fast.ENGINE_REQUESTS):
        raise ValueError("Há uma compilação ativa. Feche o JoiPlay e conclua o fluxo pendente.")
    allowed = {PORTRAIT, PBS, TRAINER_TYPES, ECONOMY, fast.CACHE, fast.KANTO, fast.BUILD}
    backup = game.parent / (".blue-kanto-preview-" + fast.digest(str(game).encode())[:20])
    if (game / journal.RECOVERY_FILE).exists() or (game / journal.RECOVERY_FILE).is_symlink():
        if not apply and not undo:
            raise ValueError("Atualização interrompida. Repita a opção que você iniciou para recuperar.")
        with journal.update_lock(game):
            pending = journal.recovery_plan(game)
            if pending and (pending.get("baseline") != HOTFIX or not pending["rows"].keys() <= allowed | {MARKER}):
                raise ValueError("Há outra atualização interrompida; não iniciar a prévia.")
            if pending:
                journal.recover_under_lock(game, backup, pending)
    marker = fast.safe_file(game, MARKER, fast.MAX_CACHE)
    info = json.loads(marker)
    stamp = info.get("source_update", {})
    if (info["schema"] != 1 or info["channel"] != "multiregion" or stamp.get("mode") != MODE or
            stamp.get("recipe_revision") != info["revision"] or BASES.get(stamp.get("release")) != info["revision"]):
        raise ValueError("A versão instalada mudou ou não é a oficial compatível.")
    state = info.get("kanto_test_preview")
    expected_state = {"id": HOTFIX, "surge": SURGE_FIX, "potion": POTION_FIX}
    if state is not None and state != expected_state:
        raise ValueError("Outra prévia está instalada. Não sobrepor esta alteração.")
    files = info["files"]
    if allowed & info.get("immutable", {}).keys():
        raise ValueError("O delta contém um arquivo protegido contra escrita.")
    old = {name: fast.installed_file(game, files, name, fast.MAX_CACHE) for name in sorted(allowed)}
    if bool(state) == (not undo):
        return "Prévia já aplicada." if state else "Prévia já removida."
    old_name, new_name = (NEW_NAME, OLD_NAME) if undo else (OLD_NAME, NEW_NAME)
    old_portrait, new_portrait = (NEW_PORTRAIT_SHA, OLD_PORTRAIT_SHA) if undo else (OLD_PORTRAIT_SHA, NEW_PORTRAIT_SHA)
    stock = NEW_PORTRAIT if not undo else OLD_PORTRAIT
    donor = fast.installed_file(game, files, stock)
    if (fast.digest(old[PORTRAIT]) != old_portrait or fast.digest(donor) != new_portrait or
            not donor.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError("O retrato local não corresponde à arte oficial esperada.")
    old_sha, new_sha = (NEW_ECONOMY_SHA, OLD_ECONOMY_SHA) if undo else (OLD_ECONOMY_SHA, NEW_ECONOMY_SHA)
    combined = fast.normalize(old[ECONOMY])
    if fast.digest(combined) != old_sha or (undo and not combined.endswith(POTION)):
        raise ValueError("Economy.rb não corresponde ao código auditado.")
    # Follow the installed source line endings, and match the precise suffix
    # before undoing instead of computing a vague count of trailing bytes.
    addition = POTION.replace(b"\n", b"\r\n") if b"\r\n" in old[ECONOMY] else POTION
    if undo and not old[ECONOMY].endswith(addition):
        raise ValueError("A Poção instalada não contém o sufixo exato da prévia.")
    wanted = old[ECONOMY][:-len(addition)] if undo else old[ECONOMY] + addition
    if fast.digest(fast.normalize(wanted)) != new_sha:
        raise ValueError("O código novo da Poção diverge da correção oficial.")
    before, after = fingerprint(fast, game, info, wanted)
    build = old[fast.BUILD]
    revision = info["revision"].encode()
    if (build.splitlines().count(b"Revision: " + revision) != 1 or
            build.splitlines().count(b"Plugins-SHA256: " + before.encode()) != 1):
        raise ValueError("A compilação instalada não confere com as fontes.")
    build, n = re.subn(rb"(?m)^Plugins-SHA256: " + before.encode() + rb"(?=\r?$)",
                       b"Plugins-SHA256: " + after.encode(), build)
    if n != 1:
        raise ValueError("Impressão digital da compilação não é única.")
    kanto = json.loads(old[fast.KANTO])
    hashes = kanto["installed_sha256"]
    if (kanto["schema"] != 1 or kanto["source"] != "Essentials FRLG 21.1" or
            kanto["content_stage"] != "K06_CELADON_SERVICES" or len(kanto["maps"]) != 182):
        raise ValueError("Recibo Kanto de 182 mapas esperado.")
    candidates = {
        PORTRAIT: donor, PBS: pbs_change(old[PBS], old_name, new_name),
        TRAINER_TYPES: trainer_types_change(fast, marshal, old[TRAINER_TYPES], old_name, new_name),
        ECONOMY: wanted, fast.CACHE: replace_economy(fast, marshal, old[fast.CACHE], old[ECONOMY], wanted),
        fast.BUILD: build,
    }
    receipt = old[fast.KANTO]
    for rel in (PORTRAIT, PBS, TRAINER_TYPES):
        keys = [k for k in hashes if k.replace("\\", "/") == rel]
        if (rel != TRAINER_TYPES and not keys) or any(hashes[k] != fast.digest(old[rel]) for k in keys):
            raise ValueError("Recibo Kanto diverge: " + rel)
        for k in keys:
            old_hash = hashes[k].encode("ascii")
            new_hash = fast.digest(candidates[rel])
            literal = re.escape(json.dumps(k, ensure_ascii=True).encode())
            pattern = rb"(" + literal + rb"\s*:\s*\")" + old_hash + rb"(?=\")"
            receipt, count = re.subn(pattern, lambda m: m[1] + new_hash.encode("ascii"), receipt)
            if count != 1:
                raise ValueError("Hash Kanto sem preimagem única: " + rel)
            hashes[k] = new_hash
    if json.loads(receipt) != kanto:
        raise ValueError("A correção afetaria outros campos do recibo Kanto.")
    candidates[fast.KANTO] = receipt
    assert candidates.keys() == allowed
    changed = {name: fast.row(payload) for name, payload in candidates.items()}
    if not apply and not undo:
        return f"Prévia conferida: {len(changed)} arquivos, {sum(x['size'] for x in changed.values()):,} bytes. Nada gravado."
    target = {**info, "files": {**files, **changed}}
    if undo:
        target.pop("kanto_test_preview")
    else:
        target["kanto_test_preview"] = expected_state
    def verify(path):
        for rel in changed:
            if fast.row(fast.safe_file(path, rel, fast.MAX_CACHE)) != changed[rel]:
                raise ValueError("O delta gravado diverge: " + rel)
    with tempfile.TemporaryDirectory(prefix=".blue-kanto-preview-stage-", dir=game.parent) as td:
        staged = Path(td)
        for rel, payload in candidates.items():
            journal.atomic_file(staged / rel, payload)
        journal.commit_local(game, staged, changed, json.dumps(target, sort_keys=True).encode(),
                             backup, verify=verify, before_marker=marker, baseline=HOTFIX,
                             before_files={name: files[name] for name in changed})
    return "Prévia removida. Saves preservados." if undo else "Prévia aplicada: Surge e Poção. Saves preservados."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true")
    group.add_argument("--undo", action="store_true")
    args = parser.parse_args()
    game = args.game.absolute()
    fast, journal, marshal = official_import(game)
    print(preview(game, fast, journal, marshal, apply=args.apply, undo=args.undo))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as err:
        raise SystemExit("PRÉVIA NÃO APLICADA: " + str(err))
