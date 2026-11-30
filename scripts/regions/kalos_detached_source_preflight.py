"""Check detached Kalos PBS and unmounted source inputs; not an installer."""

from collections.abc import Mapping
from hashlib import sha256
import json
import re


_PLAN = "kalos-opening-install-plan.json"
_METADATA = "PBS/map_metadata_kalos_opening.txt"
_PBS = re.compile(r"PBS/(?:encounters|trainers|trainer_types)_kalos_[a-z0-9_]+\.txt")
_RUNTIME = re.compile(r"Kalos[A-Za-z0-9]+\.rb")
_REVIEW_DATA = frozenset({"kalos-coastal-dex-source.json", "kalos-coastal-dex-mount-plan.json"})
_SHA = re.compile(r"[a-f0-9]{64}")
_CHANNELS = frozenset({"windows", "android_by_source"})


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _schema(record):
    return isinstance(record, Mapping) and type(record.get("schema")) is int and record["schema"] == 1


def _sha(value):
    return type(value) is str and _SHA.fullmatch(value) is not None


def _digest(value):
    _require(type(value) is bytes and value, "Artefato Kalos sem bytes.")
    return sha256(value).hexdigest()


def _unique_json(rows):
    result = {}
    for key, value in rows:
        _require(key not in result, "Campo duplicado no plano Kalos: " + key)
        result[key] = value
    return result


def _kind(path):
    if type(path) is not str:
        return None
    if path == _METADATA or _PBS.fullmatch(path):
        return "pbs"
    if _RUNTIME.fullmatch(path) or path in _REVIEW_DATA:
        return "unmounted"
    # Recognize map artifacts only to leave them out of this check. Never
    # parse a MapID, open their bytes, or pass them to the result.
    if path == "MapInfos.rxdata" or re.fullmatch(r"Map[0-9]{3}\.rxdata", path):
        return "excluded_map"
    if path == _PLAN:
        return "plan"
    return None


def _claims(plan):
    changes, unmounted = plan.get("file_changes"), plan.get("unmounted_runtime")
    _require(type(changes) is list and type(unmounted) is list,
             "Listas de origem ou de destinos ausentes no plano.")
    pbs_hashes, unmounted_hashes, seen = {}, {}, set()
    for row in changes:
        _require(isinstance(row, Mapping), "Entrada de destino Kalos inválida.")
        source, destination = row.get("source"), row.get("destination")
        kind = _kind(source)
        _require(kind in ("pbs", "excluded_map") and source not in seen,
                 "Origem do plano não reconhecida ou repetida.")
        seen.add(source)
        if kind == "excluded_map":
            _require(destination == "Data/" + source, "Um artefato excluído aponta a destino diferente.")
            continue
        expected = {"source", "destination", "mode", "expected_previous_sha256", "new_sha256"}
        _require(set(row) == expected and destination == source and row["mode"] == "create_only"
                 and row["expected_previous_sha256"] is None and _sha(row["new_sha256"]),
                 "PBS só admite criação, sem substituição ou destino alternativo.")
        pbs_hashes[source] = row["new_sha256"]
    for row in unmounted:
        _require(isinstance(row, Mapping) and set(row) == {"path", "sha256"},
                 "Origem de Ruby ou de dados de revisão não é uma fonte destacada.")
        path, expected = row["path"], row["sha256"]
        _require(_kind(path) == "unmounted" and path not in seen and _sha(expected),
                 "Origem não montada inválida, repetida ou sem SHA-256.")
        seen.add(path)
        unmounted_hashes[path] = expected
    _require(_METADATA in pbs_hashes, "Metadados PBS Kalos ausentes do recorte.")
    names = [path.casefold() for path in pbs_hashes | unmounted_hashes]
    _require(len(names) == len(set(names)), "Origens colidem ao ignorar caixa.")
    return pbs_hashes, unmounted_hashes


def _observed_pbs(snapshot, channel, stage_digest):
    _require(_schema(snapshot) and snapshot.get("channel") == channel
             and snapshot.get("base_mapinfos_sha256") == stage_digest
             and snapshot.get("pbs_directory") == "regular_directory"
             and snapshot.get("complete") is True,
             "Inventário PBS precisa ser completo, normal e do mesmo canal e etapa.")
    entries = snapshot.get("entries")
    _require(type(entries) is list, "Inventário de nomes PBS inválido.")
    limits = frozenset({"file", "directory", "symlink", "other"})
    seen, present = set(), set()
    for entry in entries:
        _require(isinstance(entry, Mapping) and set(entry) == {"name", "kind"},
                 "Entrada de inventário PBS inválida.")
        name, kind = entry["name"], entry["kind"]
        _require(type(name) is str and name not in seen and bool(name)
                 and not name.endswith((" ", ".")) and not any(ch in name for ch in '/\\:*?"<>|')
                 and all(ord(ch) >= 32 for ch in name)
                 and type(kind) is str and kind in limits,
                 "Nome duplicado, ambíguo ou não direto no inventário PBS.")
        seen.add(name)
        present.add(name.casefold())
    return present


def verify_kalos_detached_sources(*, channel, expected_stage_sha256, opening_manifest,
                                  plan_bytes, fragments, pbs_snapshot):
    """Reconcile the trusted detached manifest, source bytes and caller's PBS inventory.

    No I/O, native loading, filesystem paths to open, or approval of writes.
    SHA-256 binds bytes to evidence; caller is responsible for provenance.
    """
    _require(type(channel) is str and channel in _CHANNELS and _sha(expected_stage_sha256),
             "Informe canal e SHA-256 esperado da etapa, de fonte independente.")
    _require(_schema(opening_manifest) and opening_manifest.get("region") == "KALOS"
             and opening_manifest.get("status") == "RESERVED_IDS_DRAFT"
             and opening_manifest.get("installable") is False
             and opening_manifest.get("runtime_auto_enabled") is False
             and opening_manifest.get("base_mapinfos_sha256") == expected_stage_sha256,
             "Manifesto não é o rascunho isolado da etapa Kalos esperada.")
    files = opening_manifest.get("files")
    _require(isinstance(files, Mapping) and _digest(plan_bytes) == files.get(_PLAN)
             and all(_kind(path) is not None for path in files),
             "Manifesto e bytes do plano divergem, ou há tipo de origem não aceito.")
    plan = json.loads(plan_bytes.decode("utf-8"), object_pairs_hook=_unique_json)
    _require(_schema(plan) and plan.get("region") == "KALOS"
             and plan.get("status") == "UNMOUNTED_SOURCE_PLAN"
             and plan.get("can_install") is False and plan.get("runtime_ready") is False
             and plan.get("preserve_native_saves") is True
             and plan.get("base_mapinfos_sha256") == expected_stage_sha256
             and type(plan.get("publication_channels")) is list and channel in plan["publication_channels"],
             "Plano não é um rascunho Kalos de fonte isolada do canal.")
    pbs_hashes, unmounted_hashes = _claims(plan)
    expected = pbs_hashes | unmounted_hashes
    manifest_sources = {name for name in files if _kind(name) in ("pbs", "unmounted")}
    _require(set(expected) == manifest_sources and isinstance(fragments, Mapping)
             and set(fragments) == manifest_sources,
             "Origens PBS e não montadas divergem entre plano, manifesto e bytes.")
    for name, wanted in expected.items():
        _require(wanted == files[name] == _digest(fragments[name]),
                 "SHA-256 da origem diverge: " + name)
    present = _observed_pbs(pbs_snapshot, channel, expected_stage_sha256)
    conflicts = sorted(name for name in pbs_hashes if name.split("/", 1)[1].casefold() in present)
    _require(not conflicts, "Destino PBS já existe no inventário: " + ", ".join(conflicts))
    return {
        "schema": 1,
        "region": "KALOS",
        "channel": channel,
        "status": "DETACHED_KALOS_SOURCE_PREFLIGHT_ONLY",
        "planned_pbs_checked": sorted(pbs_hashes),
        "unmounted_sources_checked": sorted(unmounted_hashes),
        "maps_checked": False,
        "runtime_ready": False,
        "installable": False,
        "installed": False,
    }
