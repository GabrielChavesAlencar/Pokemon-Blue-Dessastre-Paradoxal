"""Opt-in Route 2 Flash delta for audited Android source installs (draft)."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zlib

BASES = {106: "71845b8dd1bc4040ba4b11470e0e69c18d501422",
         113: "f16709dc4d4af8638933a2e93aa8e89ecafd8dd2"}
FIX = "84873e033160a968ff666227987d9e2f77eff314"
SOURCE_FIX = FIX
PROFILE = "kanto-route2-flash-v1"
KEY = "BLUE_KANTO_HM_FLASH"
ITEMS = "Data/items.dat"
PBS = "PBS/items_kanto.txt"
REGIONAL = "Plugins/ZZZZ Blue Story and Presentation/RegionalPolicy.rb"
MARKER = "Data/blue-update.json"
OLD_FIELD_SHA = "0d31b91dfa488ab824bd6d20dfbfceb0901e77a4187ca5f578ee0f7df966db68"
NEW_FIELD_SHA = "768130c79562157a1b07e2d4ceba895bf6a993ab02cf7266db027203d065f890"
OLD_POLICY_SHA = "c82cbf3bcaf5e678e4a5e8749d2f9a624da7deee42bfdca7cc6a59983f463834"
NEW_POLICY_SHA = "d6221837db67ebd7cd4b1f4ad607a77be8990f0ad6a9b40948042c3f19d33c5a"
ITEM_SOURCE = b"""[BLUE_KANTO_HM_FLASH]
Name = HM Kanto
NamePlural = HMs Kanto
Pocket = 9
Price = 0
FieldUse = HM
Consumable = false
Move = FLASH
Description = Teaches Flash to a compatible Pokemon. It can illuminate dark caves.
"""
DESCRIPTION = b"Teaches Flash to a compatible Pokemon. It can illuminate dark caves."


def attrs():
    return {
        "@id": KEY, "@real_name": b"HM Kanto", "@real_name_plural": b"HMs Kanto",
        "@real_portion_name": None, "@real_portion_name_plural": None, "@pocket": 9,
        "@price": 0, "@sell_price": 0, "@bp_price": 1, "@field_use": 4,
        "@battle_use": 0, "@flags": [], "@consumable": False, "@show_quantity": None,
        "@move": "FLASH", "@real_description": DESCRIPTION, "@pbs_file_suffix": b"kanto",
        "@real_held_description": None, "@zcombo": [],
    }


def encode_leaf(marshal, value):
    if isinstance(value, str):
        raw = value.encode("ascii")
        return b":" + marshal.integer(len(raw)) + raw
    if isinstance(value, bytes):
        # Authored PBS text is UTF-8 in the native compiler.
        return b'I"' + marshal.integer(len(value)) + value + b"\x06:\x06ET"
    if value is None:
        return b"0"
    if value is False:
        return b"F"
    if type(value) is int:
        return b"i" + marshal.integer(value)
    if value == []:
        return b"[\0"
    raise ValueError("Campo nativo não previsto.")


def items_append(marshal, raw):
    table = marshal.loads(raw)
    if not isinstance(table, dict) or KEY in table or raw[2:3] != b"{":
        raise ValueError("Catálogo de itens inesperado ou Flash já registrado.")
    on_disk = marshal.Reader(raw)
    on_disk.take(1)
    if on_disk.count() != len(table):
        raise ValueError("Catálogo de itens com chaves duplicadas.")
    wanted = attrs()
    hm = table.get("HM05")
    tm = table.get("TM70")
    if (not isinstance(hm, marshal.RubyObject) or hm.name != "GameData::Item"
            or set(hm.attrs) != set(wanted)
            or hm.attrs["@id"] != "HM05" or hm.attrs["@move"] != "WATERFALL"
            or hm.attrs["@pocket"] != 9 or hm.attrs["@field_use"] != 4
            or hm.attrs["@consumable"] is not False
            or not isinstance(tm, marshal.RubyObject) or tm.name != "GameData::Item"
            or tm.attrs.get("@move") != "FLASH" or tm.attrs.get("@field_use") == 4):
        raise ValueError("Catálogo base não comprova HM05 Waterfall e TM70 Flash.")
    dump = lambda value: encode_leaf(marshal, value)
    new_record = b"o" + dump("GameData::Item") + marshal.integer(len(wanted))
    new_record += b"".join(dump(k) + dump(v) for k, v in wanted.items())
    out = b"\x04\x08{" + marshal.integer(len(table) + 1) + raw[on_disk.i:] + dump(KEY) + new_record
    table[KEY] = marshal.RubyObject("GameData::Item", wanted)
    if marshal.loads(out) != table:
        raise ValueError("Uma entrada nativa não relacionada seria alterada.")
    return out


def patch_cache(fast, marshal, raw, updates):
    reader, table = fast.cache_table(raw)
    changes = []
    for filename, (group, before, after) in updates.items():
        value = fast.unique_script(table, filename, group)
        if fast.normalize(fast.inflate(value)) != fast.normalize(before):
            raise ValueError("Cache e fonte divergem: " + filename.decode())
        span = reader.spans.get(id(value))
        if span is None or reader.links[span[0]]:
            raise ValueError("Script compilado possui referência compartilhada.")
        _, start, end = span
        packed = zlib.compress(after)
        changes.append((start, end, b'"' + marshal.integer(len(packed)) + packed))
    out = raw
    for start, end, value in sorted(changes, reverse=True):
        if raw[start:start + 1] != b'"':
            raise ValueError("Campo nativo inesperado no cache.")
        out = out[:start] + value + out[end:]
    _, verified = fast.cache_table(out)
    for name, (group, _, after) in updates.items():
        if fast.inflate(fast.unique_script(verified, name, group)) != after:
            raise ValueError("Correção não está no cache de plugins.")
    if [x for x in verified if x[1] not in updates] != [x for x in table if x[1] not in updates]:
        raise ValueError("A alteração não preserva os outros plugins compilados.")
    return out


def sources(game, recipe, fast, old, field_path, policy_path):
    # Preserve the exact published K04 boundary; a local variant is not
    # safe to replace, including a prior independent Flash modification.
    old_field = fast.safe_file(recipe/"scripts/regions", "KantoK04Field.rb")
    field = fast.normalize(field_path.read_bytes())
    policy = fast.normalize(policy_path.read_bytes())
    fixed = ((old_field, OLD_FIELD_SHA), (field, NEW_FIELD_SHA),
             (old[REGIONAL], OLD_POLICY_SHA), (policy, NEW_POLICY_SHA))
    if any(fast.digest(fast.normalize(raw)) != sha for raw, sha in fixed):
        raise ValueError("As fontes da Rota 2 não são as revisões oficiais esperadas.")
    primary = old[fast.RUNTIME]
    # Verify complete composed source, then replace the corresponding block
    # without normalizing anyone else's code or touching the suffix.
    fast.check_runtime(recipe, primary, 95)
    candidates = [(old_field.strip(), field.strip())]
    crlf = tuple(x.replace(b"\n", b"\r\n") for x in candidates[0])
    if crlf != candidates[0]:
        candidates.append(crlf)
    matches = [(before, after) for before, after in candidates if primary.count(before) == 1]
    if len(matches) != 1:
        raise ValueError("O trecho K04 não possui posição única no runtime Kanto.")
    return primary.replace(*matches[0], 1), policy


def fingerprints(game, fast, info, replacements):
    mutable, immutable = info["files"], info.get("immutable", {})
    if not isinstance(immutable, dict):
        raise ValueError("Inventário imutável inválido.")
    directory = game / "Plugins"
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("Diretório Plugins inválido.")
    old, new = hashlib.sha256(), hashlib.sha256()
    names = set()
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Diretório Plugins contém caminho indireto.")
        if not path.is_file() or path.suffix.lower() not in (".rb", ".txt"):
            continue
        rel = path.relative_to(game).as_posix()
        if (rel in mutable) == (rel in immutable):
            raise ValueError("Fonte de plugin não confirmada: " + rel)
        names.add(rel)
        raw = fast.installed_file(game, mutable if rel in mutable else immutable, rel)
        old.update(rel.encode() + fast.normalize(raw))
        new.update(rel.encode() + fast.normalize(replacements.get(rel, raw)))
    expected = {name for name in mutable.keys() | immutable.keys()
                if name.startswith("Plugins/") and Path(name).suffix.lower() in (".rb", ".txt")}
    if names != expected or not replacements.keys() <= names:
        raise ValueError("Inventário de plugins incompleto.")
    return old.hexdigest(), new.hexdigest()


def applicable(info):
    stamp = info.get("source_update")
    return (info.get("schema") == 1 and info.get("channel") == "multiregion" and isinstance(stamp, dict)
            and stamp.get("mode") == "pinned-world-sources"
            and info.get("revision") in BASES.values()
            and BASES.get(stamp.get("release")) == info.get("revision") == stamp.get("recipe_revision"))


def open_recipe(game):
    if game != game.resolve() or not (game/"Game.exe").is_file():
        raise ValueError("Aponte a instalação Android real e direta, fora de Compilar-Fontes.")
    marker = game / MARKER
    if marker.resolve() != marker or not marker.is_file() or marker.stat().st_size > 32_000_000:
        raise ValueError("Marcador da instalação ausente ou inválido.")
    info = json.loads(marker.read_bytes())
    if not applicable(info):
        raise ValueError("Delta apenas para Android pelas fontes 106/113.")
    home = Path.home()/".cache/pokemon-blue-android/fontes"/hashlib.sha256(str(game).encode()).hexdigest()[:24]
    checkout = home.resolve()/info["revision"]
    if checkout.resolve() != checkout or not checkout.is_dir() or not (checkout/".git").is_dir():
        raise ValueError("Receita oficial instalada não está no cache.")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=checkout, timeout=20).strip()
    url = b"https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git"
    if (git("rev-parse", "HEAD") != info["revision"].encode() or git("remote", "get-url", "origin") != url
            or git("status", "--porcelain", "--untracked-files=all", "--", "scripts", "server")):
        raise ValueError("Cache oficial precisa corresponder à revisão instalada.")
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(checkout), str(checkout/"scripts/regions")]
    from scripts.android import source_update as journal, world_source_fast as fast
    from server import ruby_marshal as marshal
    return checkout, fast, journal, marshal


def codepaths(fast):
    return {PBS, ITEMS, REGIONAL, fast.RUNTIME, fast.KANTO, fast.CACHE, fast.BUILD}


def plan(game, recipe, field, policy, fast, marshal):
    before = fast.safe_file(game, MARKER, fast.MAX_CACHE)
    info = json.loads(before)
    if not applicable(info):
        raise ValueError("Instalação incompatível ou alterada.")
    if any((game/name).exists() or (game/name).is_symlink() for name in fast.ENGINE_REQUESTS):
        raise ValueError("Compilação ativa; fechar o jogo antes da prévia.")
    if (info.get("kanto_flash_test_preview") is not None and
            info["kanto_flash_test_preview"] != {"id": PROFILE, "source": SOURCE_FIX}):
        raise ValueError("Outra prévia de Flash está registrada.")
    allowed = codepaths(fast)
    files = info["files"]
    if allowed & info.get("immutable", {}).keys():
        raise ValueError("Arquivo desejado está protegido contra escrita.")
    old = {rel: fast.installed_file(game, files, rel, fast.MAX_CACHE) for rel in sorted(allowed)}
    if info.get("kanto_flash_test_preview"):
        return before, info, {}
    affected = {}
    for p in sorted((game/"PBS").glob("items*.txt")):
        data = fast.safe_file(game, p.relative_to(game).as_posix(), fast.MAX_CACHE)
        if re.search(rb"(?im)^\[\s*" + KEY.encode() + rb"\s*\]", data):
            raise ValueError("Já existe uma definição da MO Flash no PBS.")
    affected[PBS] = old[PBS] + b"\n" + ITEM_SOURCE
    affected[ITEMS] = items_append(marshal, old[ITEMS])
    affected[fast.RUNTIME], affected[REGIONAL] = sources(game, recipe, fast, old, field, policy)
    swaps = {
        b"KantoPilot.rb": (b"Blue Kanto Pilot", old[fast.RUNTIME], affected[fast.RUNTIME]),
        b"RegionalPolicy.rb": (b"Blue Battle Presentation and Story", old[REGIONAL], affected[REGIONAL]),
    }
    affected[fast.CACHE] = patch_cache(fast, marshal, old[fast.CACHE], swaps)
    old_hash, new_hash = fingerprints(game, fast, info,
                                      {rel: affected[rel] for rel in (fast.RUNTIME, REGIONAL)})
    if old[fast.BUILD].splitlines().count(b"Revision: " + info["revision"].encode()) != 1:
        raise ValueError("Metadados da compilação não correspondem à revisão.")
    affected[fast.BUILD], n = re.subn(
        rb"(?m)^Plugins-SHA256: " + old_hash.encode() + rb"(?=\r?$)",
        b"Plugins-SHA256: " + new_hash.encode(), old[fast.BUILD])
    if n != 1:
        raise ValueError("Impressão digital dos plugins instalados não confere.")

    proof = json.loads(old[fast.KANTO])
    if (proof.get("schema") != 1 or proof.get("source") != "Essentials FRLG 21.1"
            or proof.get("content_stage") != "K06_CELADON_SERVICES" or len(proof.get("maps", {})) != 182):
        raise ValueError("Apenas a instalação Kanto K06 de 182 mapas é suportada.")
    hashes = proof["installed_sha256"]
    receipt = old[fast.KANTO]
    for rel in (PBS, ITEMS, fast.RUNTIME):
        keys = [k for k in hashes if k.replace("\\", "/") == rel]
        if (rel != ITEMS and not keys) or any(hashes[k] != fast.digest(old[rel]) for k in keys):
            raise ValueError("Recibo Kanto diverge: " + rel)
        for key in keys:
            label = re.escape(json.dumps(key, ensure_ascii=True).encode())
            new_sha = fast.digest(affected[rel])
            pattern = rb"(" + label + rb"\s*:\s*\")" + hashes[key].encode() + rb"(?=\")"
            receipt, n = re.subn(pattern, lambda m: m[1] + new_sha.encode(), receipt)
            if n != 1:
                raise ValueError("Hash Kanto sem efeito único.")
            hashes[key] = new_sha
    if json.loads(receipt) != proof:
        raise ValueError("Recibo Kanto mudaria campos não previstos.")
    affected[fast.KANTO] = receipt
    return before, info, affected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("field", type=Path, help="KantoK04Field.rb da revisão da correção")
    p.add_argument("policy", type=Path, help="RegionalPolicy.rb da revisão da correção")
    p.add_argument("--apply-isolated", action="store_true",
                   help="Mutação autorizada somente em perfil de teste descartável, não em save ativo")
    args = p.parse_args()
    game = args.game.absolute()
    if args.apply_isolated and not game.name.endswith("-FlashQA"):
        raise ValueError("Modo de teste só aceita a pasta isolada sufixada -FlashQA.")
    recipe, fast, journal, marshal = open_recipe(game)
    backup = game.parent / (".blue-kanto-flash-" + fast.digest(str(game).encode())[:20])
    if (game / journal.RECOVERY_FILE).exists() or (game / journal.RECOVERY_FILE).is_symlink():
        if not args.apply_isolated:
            raise ValueError("Transação interrompida; repita a operação explícita que iniciou.")
        with journal.update_lock(game):
            pending = journal.recovery_plan(game)
            if pending and (pending.get("baseline") != PROFILE or
                            not pending["rows"].keys() <= codepaths(fast) | {MARKER}):
                raise ValueError("Outra atualização interrompida precisa ser tratada primeiro.")
            if pending:
                journal.recover_under_lock(game, backup, pending)
    before, info, affected = plan(game, recipe, args.field, args.policy, fast, marshal)
    if not affected:
        print("Prévia de Flash já instalada.")
        return
    if not args.apply_isolated:
        print(f"Prévia verificada: {len(affected)} arquivos. Nenhum arquivo do jogo gravado.")
        return
    files = info["files"]
    changed = {rel: fast.row(raw) for rel, raw in affected.items()}
    target = {**info, "files": {**files, **changed},
              "kanto_flash_test_preview": {"id": PROFILE, "source": SOURCE_FIX}}
    def verify(installed):
        for rel, row in changed.items():
            if fast.row(fast.safe_file(installed, rel, fast.MAX_CACHE)) != row:
                raise ValueError("Arquivo gravado diverge: " + rel)
    with tempfile.TemporaryDirectory(prefix=".blue-flash-stage-", dir=game.parent) as stage:
        stage = Path(stage)
        for rel, raw in affected.items():
            journal.atomic_file(stage/rel, raw)
        journal.commit_local(game, stage, changed, json.dumps(target, sort_keys=True).encode(),
                             backup, verify=verify, before_marker=before, baseline=PROFILE,
                             before_files={rel: files[rel] for rel in changed})
    print("Prévia Flash aplicada no perfil isolado. Não use este perfil para salvar progresso permanente.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as err:
        raise SystemExit("PRÉVIA NÃO APLICADA: " + str(err))
