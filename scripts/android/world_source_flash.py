"""Official no-copy Route 2 Flash transition for the audited Android world recipe."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import re
import subprocess
import tempfile
import zlib

from scripts.android import source_update as journal, world_source_fast as fast
from server import ruby_marshal as marshal

BASES = {106: "71845b8dd1bc4040ba4b11470e0e69c18d501422",
         113: "f16709dc4d4af8638933a2e93aa8e89ecafd8dd2"}
FIX = "84873e033160a968ff666227987d9e2f77eff314"
SCOPE = "99f5f8221bf7f385eeef43b0d8ef4028fe2ac10b7585149e4b95e418514d6668"
PROFILE = "k06-route2-flash-v1:" + SCOPE
JOURNAL = "android-world-source-flash-v1"
FIRST = 114
LEGACY_RUNTIME = "0f4d41142907027d281ad8f3ce70d1c8bdab0abe8f89080f43b701c6b6e903b2"
OLD_RUNTIME = "4d8c5a83905801b3f2e0fde4bd7b0ccaf63712c54adad1f50fd96ff567bb75d2"
NEW_RUNTIME = "bcc34f0e1cdd281e10a1a3ab767ec76049aacb8241b32361233e69bd9a5c0485"
INDEPENDENT_PREVIEW_JOURNAL = "kanto-surge-potion-v1"
PREVIEW_BLOCK = (
    "Prévia de Surge/Poção ativa ou interrompida. Na versão Android 106/113, use primeiro o comando "
    "original da prévia com --undo, feche o JoiPlay e execute novamente o atualizador sem cópia. "
    "Nenhum arquivo do jogo foi alterado."
)
KEY = "BLUE_KANTO_HM_FLASH"
ITEMS = "Data/items.dat"
PBS = "PBS/items_kanto.txt"
REGIONAL = "Plugins/ZZZZ Blue Story and Presentation/RegionalPolicy.rb"
MARKER = "Data/blue-update.json"
OLD_FIELD_SHA = "0d31b91dfa488ab824bd6d20dfbfceb0901e77a4187ca5f578ee0f7df966db68"
NEW_FIELD_SHA = "768130c79562157a1b07e2d4ceba895bf6a993ab02cf7266db027203d065f890"
OLD_POLICY_SHA = "c82cbf3bcaf5e678e4a5e8749d2f9a624da7deee42bfdca7cc6a59983f463834"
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


def patch_cache(raw, updates):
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


def fingerprints(game, info, replacements):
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



WRITABLE = fast.FAST_WRITABLE | {PBS, ITEMS}
ADAPTERS = fast.UPDATER_ADAPTERS | {"world_source_flash.py"}
COMPILED_NAMES = {
    fast.RUNTIME: (b"KantoPilot.rb", b"Blue Kanto Pilot"),
    REGIONAL: (b"RegionalPolicy.rb", b"Blue Battle Presentation and Story"),
    fast.MOBILE: (b"Mobile.rb", None),
}


def verify_target(project, revision):
    """Pin the exact 113 payload plus only the Route 2 aide source."""
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Revisão de Flash inválida.")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=project, stderr=subprocess.PIPE, timeout=30)

    def entries(tree):
        return [line.decode("utf8").split("\t", 1) for line in git("ls-tree", "-z", tree).split(b"\0") if line]

    if git("rev-parse", "HEAD").strip().decode("ascii") != revision:
        raise ValueError("A revisão não corresponde à receita Flash.")
    root = {name: header for header, name in entries("HEAD")}
    if any(root.get(k) != "040000 tree " + v for k, v in fast.APPROVED_ROOT_TREES.items()):
        raise ValueError("A receita Flash contém dados ou ativos fora do escopo auditado.")
    lines = []
    for path, skip in (("scripts", {"android"}), ("scripts/android", ADAPTERS)):
        lines += [" ".join((path, name, header)) for header, name in entries("HEAD:" + path) if name not in skip]
    if (fast.digest(("\n".join(sorted(lines)) + "\n").encode()) != SCOPE or
            git("status", "--porcelain", "--untracked-files=no", "--", "scripts", "data", "assets", "server")):
        raise ValueError("A receita contém mudanças fora da correção Flash auditada.")


def normalized_sha(data):
    return fast.digest(fast.normalize(data))


def replace_runtime(prior, wanted):
    """Replace only the anchored K04 block, preserving all other bytes."""
    if normalized_sha(prior) != OLD_RUNTIME or normalized_sha(wanted) != NEW_FIELD_SHA:
        raise ValueError("A fonte instalada da Rota 2 não é a revisão auditada.")
    # Derive the anchor from the pinned replacement.
    anchor = wanted.splitlines()[0]
    if not anchor or prior.count(anchor) != 1:
        raise ValueError("Trecho K04 sem posição única.")
    begin = prior.index(anchor)
    start_line_count = 27
    before = b"".join(prior[begin:].splitlines(keepends=True)[:start_line_count])
    if normalized_sha(before) != OLD_FIELD_SHA:
        raise ValueError("Trecho K04 sem limite confiável.")
    incoming = fast.normalize(wanted)
    if b"\r\n" in before:
        incoming = incoming.replace(b"\n", b"\r\n")
    result = prior[:begin] + incoming + prior[begin+len(before):]
    if normalized_sha(result) != NEW_RUNTIME:
        raise ValueError("O conjunto de módulos Kanto mudou fora da Rota 2.")
    return result


def profile(info):
    stamp = info.get("source_update")
    rev = info.get("revision")
    if (info.get("schema") != 1 or info.get("channel") != "multiregion" or
            not isinstance(stamp, dict) or stamp.get("mode") != fast.MODE or
            not isinstance(rev, str) or not re.fullmatch(r"[a-f0-9]{40}", rev) or
            stamp.get("recipe_revision") != rev or type(stamp.get("release")) is not int):
        raise ValueError("Identidade da instalação Android não confirmada.")
    return stamp


def verify_proof(before, processed, *, compiled=True):
    proof = json.loads(before[fast.KANTO])
    detail = json.loads(before[fast.K06])
    mapping = proof.get("maps", {})
    if (proof.get("schema") != 1 or proof.get("source") != "Essentials FRLG 21.1" or
            proof.get("content_stage") != fast.STAGE or detail.get("stage") != fast.STAGE or
            not isinstance(mapping, dict) or len(mapping) != 182 or
            any(type(n) is not int or not 1 <= n < 1000 for n in mapping.values()) or
            len(set(mapping.values())) != 182):
        raise ValueError("A instalação precisa do recibo Kanto K06 de 182 mapas.")
    hashes = proof.get("installed_sha256")
    if not isinstance(hashes, dict):
        raise ValueError("Inventário Kanto ausente.")
    receipt = before[fast.KANTO]
    owned = (PBS, ITEMS, fast.RUNTIME) if compiled else (PBS, fast.RUNTIME)
    for rel in owned:
        keys = [k for k in hashes if k.replace("\\", "/") == rel]
        if ((rel != ITEMS and len(keys) != 1) or len(keys) > 1 or
                any(hashes[k] != fast.digest(before[rel]) for k in keys)):
            raise ValueError("Recibo Kanto diverge: " + rel)
        if rel not in processed:
            continue
        for key in keys:
            label = re.escape(json.dumps(key, ensure_ascii=True).encode())
            new_sha = fast.digest(processed[rel])
            pattern = rb"(" + label + rb'\s*:\s*")' + hashes[key].encode() + rb'(?=")'
            receipt, n = re.subn(pattern, lambda m: m[1] + new_sha.encode(), receipt)
            if n != 1:
                raise ValueError("Hash Kanto sem efeito único.")
            hashes[key] = new_sha
    if json.loads(receipt) != proof:
        raise ValueError("A correção afetaria campos não previstos do recibo Kanto.")
    return receipt


def read_build(before, info, fingerprint):
    pairs = [line.split(": ", 1) for line in before[fast.BUILD].decode("ascii").splitlines()]
    keys = {"Compatibility", "Revision", "Build-UTC", "Mobile-SHA256", "Plugins-SHA256"}
    if len(pairs) != len(keys) or any(len(pair) != 2 for pair in pairs):
        raise ValueError("Metadados Android inválidos.")
    build = dict(pairs)
    if (set(build) != keys or build["Compatibility"] != "2" or build["Revision"] != info["revision"] or
            build["Plugins-SHA256"] != fingerprint or build["Mobile-SHA256"] != normalized_sha(before[fast.MOBILE])):
        raise ValueError("Metadados Android não correspondem às fontes instaladas.")
    return build


def pbs_flash(root, info, before, present):
    paths = []
    for path in sorted((root/"PBS").glob("items*.txt")):
        rel = path.relative_to(root).as_posix()
        if rel == PBS:
            raw = before[PBS]
        elif info is None:
            raw = fast.safe_file(root, rel, fast.MAX_CACHE)
        else:
            raw = fast.installed_file(root, info["files"], rel, fast.MAX_CACHE)
        paths.extend([rel] * len(re.findall(rb"(?im)^[ \t]*(?:\xef\xbb\xbf)?\[\s*" + KEY.encode()
                                           + rb"\s*\]", raw)))
    if (paths != ([PBS] if present else []) or
            (present and fast.normalize(before[PBS]).count(ITEM_SOURCE) != 1)):
        raise ValueError("Definições da MO Flash no PBS não correspondem ao delta auditado.")


def add_flash_pbs(prior):
    ending = b"\r\n" if b"\r\n" in prior else b"\n"
    return prior + ending + ITEM_SOURCE.replace(b"\n", ending)


def prepare_fresh_source(root):
    """Stage only the authored HM and matching receipt before native compilation."""
    before = {rel: fast.safe_file(root, rel, fast.MAX_CACHE) for rel in
              (PBS, fast.KANTO, fast.K06, fast.RUNTIME)}
    if normalized_sha(before[fast.RUNTIME]) != NEW_RUNTIME:
        raise ValueError("A montagem nova não contém o evento da Rota 2 auditado.")
    pbs_flash(root, None, before, False)
    pbs = add_flash_pbs(before[PBS])
    receipt = verify_proof(before, {PBS: pbs}, compiled=False)
    # This only runs in the unpublished fresh assembly, never in an
    # installed game. The native compiler creates Data/items.dat later.
    journal.atomic_file(root/PBS, pbs)
    journal.atomic_file(root/fast.KANTO, receipt)


def check_catalogue(data):
    vals = marshal.loads(data)
    if not isinstance(vals, dict):
        raise ValueError("Catálogo de itens inválido.")
    flash, hm, tm = (vals.get(key) for key in (KEY, "HM05", "TM70"))
    if (flash != marshal.RubyObject("GameData::Item", attrs()) or
            not isinstance(hm, marshal.RubyObject) or hm.attrs.get("@move") != "WATERFALL" or
            hm.attrs.get("@field_use") != 4 or not isinstance(tm, marshal.RubyObject) or
            tm.attrs.get("@move") != "FLASH" or tm.attrs.get("@field_use") == 4):
        raise ValueError("Catálogo nativo não comprova Flash e Waterfall separados.")


def refuse_independent_preview(info, pending=None):
    if info.get("kanto_test_preview") is not None or (
            pending and pending.get("baseline") == INDEPENDENT_PREVIEW_JOURNAL):
        raise ValueError(PREVIEW_BLOCK)


def read_current(root, info):
    refuse_independent_preview(info)
    if ("kanto_flash_test_preview" in info or
            any((root / name).exists() or (root / name).is_symlink() for name in fast.ENGINE_REQUESTS)):
        raise ValueError("Feche o JoiPlay e conclua operações ou prévias pendentes antes de aplicar Flash.")
    rels = (WRITABLE - {MARKER}) | {fast.K06, fast.MOBILE, REGIONAL}
    if rels & info.get("immutable", {}).keys():
        raise ValueError("A instalação protege um dos arquivos necessários para Flash.")
    before = {rel: fast.installed_file(root, info["files"], rel, fast.MAX_CACHE) for rel in rels}
    table = fast.cache_table(before[fast.CACHE])[1]
    for rel, (filename, group) in COMPILED_NAMES.items():
        found = fast.unique_script(table, filename, group)
        if fast.normalize(fast.inflate(found)) != fast.normalize(before[rel]):
            raise ValueError("Cache nativo diverge da fonte original: " + rel)
    return before


def verify_current_flash(root, info, before=None):
    current = profile(info)
    if current.get("fast_profile") != PROFILE or current["release"] < FIRST:
        raise ValueError("Não há uma instalação Flash oficial compatível.")
    if before is None:
        before = read_current(root, info)
    if normalized_sha(before[fast.RUNTIME]) != NEW_RUNTIME or normalized_sha(before[REGIONAL]) != OLD_POLICY_SHA:
        raise ValueError("A instalação não contém o runtime Flash oficial.")
    verify_proof(before, {})
    pbs_flash(root, info, before, True)
    check_catalogue(before[ITEMS])
    old, _ = fingerprints(root, info, {})
    read_build(before, info, old)


def accepted_old_install(stamp, revision):
    """Keep 113-compatible predecessors, but never disguise a Kanto migration as Flash."""
    release = stamp["release"]
    return (BASES.get(release) == revision or fast.BASES.get(release) == revision or
            (max(fast.BASES) < release < FIRST and stamp.get("fast_profile") == fast.FAST_PROFILE))


def needs_legacy_bridge(root, previous):
    stamp = profile(previous)
    if (stamp["release"] not in (89, 93) or
            fast.BASES.get(stamp["release"]) != previous["revision"]):
        return False
    prior = fast.installed_file(root, previous["files"], fast.RUNTIME)
    return normalized_sha(prior) == LEGACY_RUNTIME


def no_copy_update(root, project, release, revision, previous):
    refuse_independent_preview(previous)
    stamp = profile(previous)
    current = stamp["release"]
    prior_flash = stamp.get("fast_profile") == PROFILE and current >= FIRST
    if (type(release) is not int or release < FIRST or release <= current or revision == previous["revision"] or
            not (accepted_old_install(stamp, previous["revision"]) or prior_flash)):
        raise ValueError("Instalação anterior ao perfil Flash auditado. Atualize primeiro para a receita oficial 113.")
    verify_target(project, revision)
    before_marker = fast.safe_file(root, MARKER, fast.MAX_CACHE)
    if json.loads(before_marker) != previous:
        raise ValueError("A instalação mudou. Feche o JoiPlay e tente novamente.")
    before = read_current(root, previous)
    affected = {}
    if prior_flash:
        verify_current_flash(root, previous, before)
    else:
        if normalized_sha(before[fast.RUNTIME]) != OLD_RUNTIME:
            raise ValueError("A versão local de Kanto precisa da atualização oficial 113 antes de Flash. Nada foi alterado.")
        pbs_flash(root, previous, before, False)
        if normalized_sha(before[REGIONAL]) != OLD_POLICY_SHA:
            raise ValueError("A política de batalhas não corresponde à versão anterior auditada.")
        field = fast.safe_file(project / "scripts/regions", "KantoK04Field.rb", fast.MAX_SCRIPT)
        affected[PBS] = add_flash_pbs(before[PBS])
        affected[ITEMS] = items_append(marshal, before[ITEMS])
        affected[fast.RUNTIME] = replace_runtime(before[fast.RUNTIME], field)
        swaps = {filename: (group, before[rel], affected[rel])
                 for rel, (filename, group) in COMPILED_NAMES.items() if rel in affected}
        # Write source files before the patched cache so a JoiPlay start does
        # not consider it stale solely due to the updater's own timestamps.
        affected[fast.CACHE] = patch_cache(before[fast.CACHE], swaps)
        affected[fast.KANTO] = verify_proof(before, affected)
    old, new = fingerprints(root, previous, {rel: affected[rel] for rel in COMPILED_NAMES if rel in affected})
    build = read_build(before, previous, old)
    affected[fast.BUILD] = (
        "Compatibility: 2\nRevision: " + revision + "\nBuild-UTC: " +
        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") +
        "\nMobile-SHA256: " + build["Mobile-SHA256"] + "\nPlugins-SHA256: " + new + "\n"
    ).encode("ascii")
    affected[fast.INSTALLER] = fast.safe_file(project / "scripts/android", "source_bootstrap.py", fast.MAX_SCRIPT)
    files = previous["files"]
    changed = {name: fast.row(raw) for name, raw in affected.items() if fast.row(raw) != files[name]}
    planned = {**previous, "revision": revision, "files": {**files, **changed},
               "source_update": {"mode": fast.MODE, "release": release, "recipe_revision": revision,
                                 "fast_profile": PROFILE}}

    def verify(root):
        for name, row in changed.items():
            if fast.row(fast.safe_file(root, name, fast.MAX_CACHE)) != row:
                raise ValueError("Arquivo Flash gravado difere da receita: " + name)
        verify_current_flash(root, planned)

    with tempfile.TemporaryDirectory(prefix=".blue-flash-stage-", dir=root.parent) as folder:
        staged = Path(folder)
        for rel in changed:
            journal.atomic_file(staged / rel, affected[rel])
        journal.commit_local(root, staged, changed, json.dumps(planned, sort_keys=True).encode(),
                             fast.backup_base(root), verify=verify, before_marker=before_marker,
                             baseline=JOURNAL, before_files={rel: files[rel] for rel in changed})
    return len(changed), sum(row["size"] for row in changed.values())
