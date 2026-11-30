"""No-copy Android updates for audited source-only release transitions.

No Ruby execution, downloads, native compilation, map changes or writes to
saves. Unsupported runtime trees are deliberately not full-copy fallbacks.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

from server.ruby_marshal import Reader, integer
from scripts.android.source_update import atomic_file, commit_local
from scripts.android.update_client import MARKER

MODE = "pinned-world-sources"
BASES = {
    89: "51810aa9733c5e9ce48da332eb815e778f82f3a8",
    93: "efbfbb8af22a5f8bd87e6be42eed29808f6f3b66",
    95: "c11648af36279aa0b042ad488292028151a7caeb",
}
OLD_BASE = "1aac3f4fb154ff152cca602458f29a7bbfded4f9243d5d97b597a89526604f76"
NEW_BASE = "3844921fc5aa47cbbdaf01645135657a5d2563fa70581fa4cc991e742727aece"
# Main c11648a/5e46f12: all data/assets/server roots and ordinary scripts.
# Only the three Android updater scripts below, tests, docs and site may vary.
APPROVED_ROOT_TREES = {
    "assets": "32ddc68749e85a77c36863c342828e62c64dc857",
    "data": "977abd0fcd45915e32bc699fa24fa53fbc4c5421",
    "server": "b44cf66943584f235b5e2d4ef3a84b3faa9a34ea",
}
APPROVED_SCRIPTS = "926ee34462041caed850303d27a4e6095e89876bb04a006d46cf2a757e65d5da"
# The reviewed Termux lock-only change does not modify the game payload.
# Normalize exactly that regular blob; all other files/revisions stay pinned.
APPROVED_TERMUX_LOCK_BLOBS = {
    "48e0a509835ab26857f8326144149a00d4f3dc83": "dadbaa39ed7370757c23e69101ea5afbdba0db95",
}
# Windows migration and collision diagnostics leave Android game data and
# runtime plugins intact. Pin each complete audited regions tree.
APPROVED_WINDOWS_MIGRATION_TREES = {
    "96f9921cc622a0e3d09ec39fc4e7114dabf9494f": "a88feab794f63166d69629f7405afc7a5cf9b009",
    "50379bafe3ab4dbb816d4a9ac5e72b25a2d3c24b": "a88feab794f63166d69629f7405afc7a5cf9b009",
}
# The launcher profile selector and its installer entry points are Windows-only.
# Accept the reviewed pair together, without exempting either path from checks.
WINDOWS_PROFILE_SCOPES = {
    (("100644", "blob", "d811923e0283debfd0d0f1a9721a879dc5af37d4"),
     ("040000", "tree", "641b75e6986351c75c44a44d72875c12a321b290")):
    (("100644", "blob", "9ce07b3bea912f817164e4c0b77f0036a4d5bbf2"),
     ("040000", "tree", "98b053220583b4a4f7eeeb78f9b13f43d5e5afe3")),
}
UPDATER_ADAPTERS = {"source_bootstrap.py", "world_source_update.py", "world_source_fast.py"}
FAST_JOURNAL = "android-world-source-fast-v1"
FAST_PROFILE = "k06-vermilion-runtime-v1:" + APPROVED_SCRIPTS
STAGE = "K06_CELADON_SERVICES"
RUNTIME = "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
CACHE = "Data/PluginScripts.rxdata"
KANTO = "Data/blue-kanto-install.json"
K06 = "Data/blue-kanto-k06-services.json"
BUILD = "Data/blue-mobile-build.txt"
MOBILE = "Plugins/ZZZZ Blue Battle Lab/Mobile.rb"
INSTALLER = "ATUALIZAR-ANDROID.py"
COMPANIONS = ("KantoK04Field.rb", "KantoK05City.rb", "KantoK05Tower.rb",
              "KantoK06CeladonServices.rb")
FAST_WRITABLE = frozenset({RUNTIME, CACHE, KANTO, BUILD, INSTALLER, MARKER})
ENGINE_REQUESTS = ("Data/blue-compile-request.txt", "Data/blue-android-build-request.txt")
MAX_CACHE = 32_000_000
MAX_SCRIPT = 1_000_000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def row(data):
    return {"size": len(data), "sha256": digest(data)}


def normalize(data):
    return data.replace(b"\r\n", b"\n")


def backup_base(root):
    # Stable across recipe revisions and distinct from the previous full-copy
    # workspace. commit_local holds the same installation lock for both modes.
    return root.parent / (".blue-fast-" + digest(str(root).encode())[:20])


def verify_target(project, revision):
    """Compare shallow checkout trees offline to the audited runtime scope."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=project, stderr=subprocess.PIPE, timeout=30)

    def entries(tree):
        records = {}
        for line in git("ls-tree", "-z", tree).split(b"\0"):
            if not line:
                continue
            header, name = line.decode("utf8").split("\t", 1)
            mode, kind, sha = header.split(" ")
            records[name] = (mode, kind, sha)
        return records

    if git("rev-parse", "HEAD").strip().decode("ascii") != revision:
        raise ValueError("A revisão da atualização rápida não corresponde à receita.")
    root = entries("HEAD")
    if any(root.get(name) != ("040000", "tree", expected) for name, expected in APPROVED_ROOT_TREES.items()):
        raise ValueError("A receita inclui dados novos sem um delta verificado. Nenhuma cópia iniciada.")
    lines = []
    for path, omit in (("scripts", {"android"}), ("scripts/android", UPDATER_ADAPTERS)):
        records = entries("HEAD:" + path)
        if path == "scripts":
            names = ("install_game.py", "windows")
            key = tuple(records.get(name) for name in names)
            if key in WINDOWS_PROFILE_SCOPES:
                records.update(zip(names, WINDOWS_PROFILE_SCOPES[key]))
        for name, record in records.items():
            if name not in omit:
                if path == "scripts/android" and name == "source_update.py" and record[:2] == ("100644", "blob"):
                    record = (*record[:2], APPROVED_TERMUX_LOCK_BLOBS.get(record[2], record[2]))
                if path == "scripts" and name == "regions" and record[:2] == ("040000", "tree"):
                    record = (*record[:2], APPROVED_WINDOWS_MIGRATION_TREES.get(record[2], record[2]))
                lines.append(" ".join((path, name, *record)))
    scope = ("\n".join(sorted(lines)) + "\n").encode()
    if digest(scope) != APPROVED_SCRIPTS or git(
        "status", "--porcelain", "--untracked-files=no", "--", "scripts", "data", "assets", "server"
    ):
        raise ValueError("A receita tem mudanças sem um delta verificado. Nenhuma cópia iniciada.")


class CacheReader(Reader):
    """Find Ruby string spans without round-tripping any uninterpreted object."""
    def __init__(self, data):
        super().__init__(data)
        self.spans = {}
        self.links = Counter()

    def read(self, depth=0):
        start = self.i
        tag = self.data[start:start + 1]
        slot = len(self.objects)
        if tag == b"@":
            self.i += 1
            try:
                self.links[self.count()] += 1
            finally:
                self.i = start
        value = super().read(depth)
        if tag == b'"':
            self.spans[id(value)] = (slot, start, self.i)
        return value


def cache_table(cache):
    reader = CacheReader(cache)
    try:
        groups = reader.read()
    except (IndexError, KeyError, TypeError, OverflowError, RecursionError) as err:
        raise ValueError("Cache de plugins inválido.") from err
    if reader.i != len(cache) or not isinstance(groups, list):
        raise ValueError("Estrutura inesperada no cache de plugins.")
    table = []
    for group in groups:
        if not isinstance(group, list) or len(group) != 3 or not isinstance(group[2], list):
            raise ValueError("Grupo inválido no cache de plugins.")
        for entry in group[2]:
            if not (isinstance(entry, list) and len(entry) == 2
                    and isinstance(entry[0], bytes) and isinstance(entry[1], bytes)):
                raise ValueError("Entrada inválida no cache de plugins.")
            table.append((group[0], entry[0], entry[1]))
    return reader, table


def unique_script(table, filename, group=None):
    matches = [(name, obj) for name, path, obj in table if path == filename]
    if len(matches) != 1 or (group is not None and matches[0][0] not in (group, group.decode("ascii"))):
        raise ValueError("Script compilado ausente, ambíguo ou de outro plugin: " + filename.decode("ascii"))
    return matches[0][1]


def inflate(compressed):
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(compressed, MAX_SCRIPT + 1)
    except zlib.error as err:
        raise ValueError("Script comprimido inválido.") from err
    if len(raw) > MAX_SCRIPT or not stream.eof or stream.unused_data or stream.unconsumed_tail:
        raise ValueError("Script comprimido truncado, excedente ou fora do limite.")
    return raw


def replace_cache(cache, prior, wanted, mobile):
    reader, table = cache_table(cache)
    filename = b"KantoPilot.rb"
    plugin = b"Blue Kanto Pilot"
    code = unique_script(table, filename, plugin)
    if normalize(inflate(code)) != normalize(prior):
        raise ValueError("KantoPilot.rb instalado difere do cache nativo; atualização rápida recusada.")
    if normalize(inflate(unique_script(table, b"Mobile.rb"))) != normalize(mobile):
        raise ValueError("Mobile.rb instalado difere do cache nativo.")
    if normalize(prior) == normalize(wanted):
        return cache
    span = reader.spans.get(id(code))
    if span is None or reader.links[span[0]]:
        raise ValueError("Script compilado referenciado por outras entradas; nada foi alterado.")
    _, start, end = span
    compressed = zlib.compress(wanted)
    patched = cache[:start + 1] + integer(len(compressed)) + compressed + cache[end:]
    _, after = cache_table(patched)
    if (normalize(inflate(unique_script(after, filename, plugin))) != normalize(wanted) or
            [entry for entry in after if entry[1] != filename] !=
            [entry for entry in table if entry[1] != filename]):
        raise ValueError("O cache novo não preserva todos os scripts anteriores.")
    return patched


def safe_file(root, name, limit=None):
    file = root / name
    if file.resolve() != file or not file.is_file():
        raise ValueError("Arquivo obrigatório ausente ou indireto: " + name)
    if limit is not None and file.stat().st_size > limit:
        raise ValueError("Arquivo acima do limite do delta: " + name)
    data = file.read_bytes()
    if limit is not None and len(data) > limit:
        raise ValueError("Arquivo acima do limite do delta: " + name)
    return data


def installed_file(root, files, name, limit=MAX_SCRIPT):
    raw = safe_file(root, name, limit)
    if row(raw) != files.get(name):
        raise ValueError("Arquivo local foi alterado depois da instalação: " + name)
    return raw


def check_runtime(project, prior, installed_release):
    regions = project / "scripts/regions"
    source = safe_file(regions, "KantoPilot.rb", MAX_SCRIPT)
    if digest(normalize(source)) != NEW_BASE:
        raise ValueError("O script de destino não é o Kanto auditado.")
    suffix = b"".join(
        b"\n" + normalize(safe_file(regions, name, MAX_SCRIPT)).strip() + b"\n"
        for name in COMPANIONS[:-1]
    ) + b"\n" + normalize(safe_file(regions, COMPANIONS[-1], MAX_SCRIPT))
    normalized = normalize(prior)
    if not normalized.endswith(suffix):
        raise ValueError("Os módulos anexos da instalação K06 não conferem.")
    old_base = normalized[:-len(suffix)]
    allowed = {OLD_BASE} if installed_release == 89 else {OLD_BASE, NEW_BASE} if installed_release == 93 else {NEW_BASE}
    if digest(old_base) not in allowed:
        raise ValueError("A base local do Kanto não corresponde à versão registrada.")
    if old_base == normalize(source):
        return prior
    # Keep the exact original bytes of every companion, even if the engine
    # installation uses CRLF and the fetched source uses LF.
    if not old_base.endswith(b"\n"):
        raise ValueError("O piloto de base auditado não termina no limite esperado.")
    prefix_lines = old_base.count(b"\n")
    offset = sum(map(len, prior.splitlines(keepends=True)[:prefix_lines]))
    if normalize(prior[:offset]) != old_base or normalize(prior[offset:]) != suffix:
        raise ValueError("Limite dos módulos K06 é ambíguo.")
    return source + prior[offset:]


def payload_fingerprints(root, files, immutable, wanted):
    directory = root / "Plugins"
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("Diretório Plugins ausente ou indireto.")
    old, new = hashlib.sha256(), hashlib.sha256()
    if not isinstance(immutable, dict):
        raise ValueError("O inventário imutável da instalação é inválido.")

    def plugin_rows(table):
        return {name: item for name, item in table.items() if name.startswith("Plugins/") and
                Path(name).suffix.lower() in (".rb", ".txt")}

    mutable_plugins, immutable_plugins = plugin_rows(files), plugin_rows(immutable)
    if mutable_plugins.keys() & immutable_plugins.keys():
        raise ValueError("Uma fonte de plugin consta nos dois inventários da instalação.")
    # package.fingerprint covers both partitions. For example, the stock
    # Auto Multi Save.rb is pinned under immutable because safe_path forbids
    # write targets whose basename begins with 'auto '. Verify it, never
    # promote it into the transaction's mutable file set.
    expected = {**mutable_plugins, **immutable_plugins}
    actual = []
    for file in sorted(directory.rglob("*")):
        if file.is_symlink():
            raise ValueError("O diretório Plugins contém um caminho indireto.")
        if file.is_file() and file.suffix.lower() in (".rb", ".txt"):
            actual.append(file.relative_to(root).as_posix())
    if set(actual) != expected.keys() or RUNTIME not in mutable_plugins or MOBILE not in mutable_plugins:
        raise ValueError("O conjunto de fontes de plugins difere da instalação registrada.")
    # Sort with Path, exactly as package.fingerprint().
    for rel in actual:
        raw = installed_file(root, expected, rel)
        label = rel.encode()
        old.update(label)
        old.update(normalize(raw))
        new.update(label)
        new.update(normalize(wanted if rel == RUNTIME else raw))
    return old.hexdigest(), new.hexdigest()


def no_copy_update(root, project, release, revision, previous):
    stamp = previous["source_update"]
    installed_release = stamp.get("release")
    before_rev = previous["revision"]
    known = BASES.get(installed_release) == before_rev
    lineage = (type(installed_release) is int and installed_release > max(BASES)
               and isinstance(before_rev, str) and re.fullmatch("[a-f0-9]{40}", before_rev)
               and stamp.get("fast_profile") == FAST_PROFILE)
    if ((not known and not lineage) or stamp.get("mode") != MODE
            or stamp.get("recipe_revision") != before_rev
            or type(release) is not int or release <= installed_release or revision == before_rev):
        raise ValueError("Esta versão ainda não tem um delta verificado sem cópia. Nada foi alterado.")
    verify_target(project, revision)
    if any((root / name).exists() or (root / name).is_symlink() for name in ENGINE_REQUESTS):
        raise ValueError("Há um pedido de compilação ativo. Feche o JoiPlay e preserve a instalação.")
    # All calculation happens before a temporary delta or an update journal
    # can be created. Only the small allowlisted files become candidates.
    before_marker = safe_file(root, MARKER, MAX_CACHE)
    if json.loads(before_marker) != previous:
        raise ValueError("O inventário do jogo mudou. Feche o JoiPlay e execute novamente.")
    files = previous["files"]
    prior = installed_file(root, files, RUNTIME)
    proof_bytes = installed_file(root, files, KANTO)
    proof = json.loads(proof_bytes)
    details = json.loads(installed_file(root, files, K06))
    hashes = proof.get("installed_sha256", {})
    mapping = proof.get("maps", {})
    variants = [name for name in hashes if name.replace("\\", "/") == RUNTIME]
    if (proof.get("schema") != 1 or proof.get("source") != "Essentials FRLG 21.1"
            or proof.get("content_stage") != STAGE or details.get("stage") != STAGE
            or not isinstance(mapping, dict) or len(mapping) != 182
            or any(type(n) is not int or not 1 <= n < 1000 for n in mapping.values())
            or len(set(mapping.values())) != 182 or variants != [RUNTIME]
            or hashes[RUNTIME] != digest(prior)):
        raise ValueError("A instalação existente não tem o recibo K06 de 182 mapas esperado.")
    mobile = installed_file(root, files, MOBILE)
    wanted = check_runtime(project, prior, installed_release)
    cache = installed_file(root, files, CACHE, MAX_CACHE)
    patched = replace_cache(cache, prior, wanted, mobile)
    old_fingerprint, new_fingerprint = payload_fingerprints(root, files, previous.get("immutable", {}), wanted)
    build = installed_file(root, files, BUILD)
    fields = [line.split(": ", 1) for line in build.decode("ascii").splitlines()]
    keys = {"Compatibility", "Revision", "Build-UTC", "Mobile-SHA256", "Plugins-SHA256"}
    if any(len(pair) != 2 for pair in fields) or len(fields) != len(keys):
        raise ValueError("Metadados da compilação Android inválidos.")
    old_build = dict(fields)
    if (set(old_build) != keys or old_build["Compatibility"] != "2"
            or old_build["Revision"] != before_rev or old_build["Mobile-SHA256"] != digest(normalize(mobile))
            or old_build["Plugins-SHA256"] != old_fingerprint):
        raise ValueError("Metadados não correspondem ao cache e às fontes da instalação.")

    candidates = {}
    if wanted != prior:
        candidates[RUNTIME] = wanted
        hashes[RUNTIME] = digest(wanted)
        candidates[KANTO] = json.dumps(proof, sort_keys=True).encode()
    if patched != cache:
        candidates[CACHE] = patched
    candidates[INSTALLER] = safe_file(project / "scripts/android", "source_bootstrap.py", MAX_SCRIPT)
    candidates[BUILD] = (
        "Compatibility: 2\nRevision: " + revision + "\nBuild-UTC: " +
        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") +
        "\nMobile-SHA256: " + old_build["Mobile-SHA256"] +
        "\nPlugins-SHA256: " + new_fingerprint + "\n"
    ).encode("ascii")
    for name in (INSTALLER,):
        installed_file(root, files, name)
    changed = {name: row(raw) for name, raw in candidates.items() if row(raw) != files[name]}
    planned = {**previous, "revision": revision, "files": {**files, **changed},
               "source_update": {"mode": MODE, "release": release, "recipe_revision": revision,
                                 "fast_profile": FAST_PROFILE}}

    def verify(installed):
        for name in changed:
            if row(safe_file(installed, name, MAX_CACHE)) != changed[name]:
                raise ValueError("O delta gravado não confere: " + name)

    with tempfile.TemporaryDirectory(prefix=".blue-delta-", dir=root.parent) as folder:
        staged = Path(folder)
        for name in changed:
            atomic_file(staged/name, candidates[name])
        commit_local(root, staged, changed, json.dumps(planned, sort_keys=True).encode(),
                     backup_base(root), verify=verify, before_marker=before_marker,
                     baseline=FAST_JOURNAL, before_files={name: files[name] for name in changed})
    return len(changed), sum(item["size"] for item in changed.values())
