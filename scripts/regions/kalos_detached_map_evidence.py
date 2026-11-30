"""Opt-in reconciliation of already reviewed Kalos map evidence, offline only."""

from collections.abc import Mapping

from scripts.regions.kalos_johto_production_maps import (
    CHANNELS, REGIONS, SHA256, Claim, digest, index,
)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _sha(value):
    return type(value) is str and SHA256.fullmatch(value) is not None


def _mapping(value):
    return isinstance(value, Mapping)


def _bytes_digest(value):
    _require(type(value) is bytes and value, "Snapshot de composição sem bytes.")
    return digest(value)


def _chain(receipt, channel):
    _require(_mapping(receipt) and type(receipt.get("schema")) is int and receipt["schema"] == 1
             and receipt.get("channel") == channel
             and receipt.get("status") == "SOURCE_COMPOSITION_ONLY"
             and receipt.get("ready") is False, "Recibo não é uma composição isolada do canal.")
    regions, chain = receipt.get("regions"), receipt.get("index_chain")
    _require(_mapping(regions) and "KALOS" in regions and set(regions) <= REGIONS
             and isinstance(chain, list) and len(chain) == len(regions),
             "Recibo sem regiões ou cadeia correspondente.")
    last = None
    seen = set()
    kalos = None
    for row in chain:
        _require(_mapping(row), "Etapa de MapInfos inválida.")
        region, before, after = row.get("region"), row.get("base_sha256"), row.get("result_sha256")
        _require(type(region) is str and region in regions and region not in seen
                 and _sha(before) and _sha(after) and before != after
                 and (last is None or last == before), "Cadeia de MapInfos descontínua ou ambígua.")
        if region == "KALOS":
            kalos = (before, after)
        seen.add(region)
        last = after
    _require(kalos is not None, "Etapa Kalos não localizada no recibo.")
    return regions["KALOS"], kalos, last


def verify_kalos_detached_maps(*, channel, approved_claim, composition_receipt,
                               opening_manifest, prior_index, final_index, fragments):
    """Cross-check detached composer artifacts against independent trusted inputs.

    approved_claim is a Claim from a separately reviewed central export.
    composition_receipt is the trusted result of the existing shared compose
    operation, not a user-provided ownership assertion. The caller, not this
    function, establishes both sources' custody. All snapshots are bytes.
    """
    _require(type(channel) is str and channel in CHANNELS
             and isinstance(approved_claim, Claim) and approved_claim.region == "KALOS"
             and approved_claim.new_game_key == "QUARTO",
             "Canal ou reserva previamente aprovada de Kalos ausente.")
    bindings = approved_claim.runtime_bindings()
    row, (before, after), last = _chain(composition_receipt, channel)
    _require(_mapping(row) and row.get("revision") == approved_claim.source_revision
             and _mapping(row.get("maps")) and row["maps"] == bindings
             and all(type(mid) is int for mid in row["maps"].values()),
             "Recibo diverge da reserva ou da revisão de Kalos.")
    _require(_mapping(opening_manifest) and type(opening_manifest.get("schema")) is int
             and opening_manifest["schema"] == 1 and opening_manifest.get("region") == "KALOS"
             and opening_manifest.get("status") == "RESERVED_IDS_DRAFT"
             and opening_manifest.get("installable") is False
             and opening_manifest.get("runtime_auto_enabled") is False
             and _mapping(opening_manifest.get("map_ids"))
             and opening_manifest["map_ids"] == bindings
             and all(type(mid) is int for mid in opening_manifest["map_ids"].values()),
             "Manifesto rascunho não corresponde à reserva revisada.")

    filenames = {key: f"Map{mid:03d}.rxdata" for key, mid in bindings.items()}
    _require(_mapping(fragments) and set(fragments) == {"MapInfos.rxdata", *filenames.values()},
             "Forneça apenas os fragmentos MapInfos e todos os mapas Kalos enumerados.")
    staged_index = fragments["MapInfos.rxdata"]
    files, maps = opening_manifest.get("files"), opening_manifest.get("maps")
    kalos_hashes = row.get("map_file_hashes")
    _require(_mapping(files) and _mapping(maps) and set(maps) == set(bindings)
             and _mapping(kalos_hashes)
             and set(kalos_hashes) == {f"Data/{name}" for name in filenames.values()},
             "Inventário rascunho ou recibo contém mapas ausentes ou extras.")

    _require(_bytes_digest(prior_index) == approved_claim.expected_base_sha256 == before
             == opening_manifest.get("base_mapinfos_sha256")
             and _bytes_digest(staged_index) == after == files.get("MapInfos.rxdata")
             and _bytes_digest(final_index) == last, "Bytes do índice divergem da cadeia aprovada.")
    old, staged, final = index(prior_index), index(staged_index), index(final_index)
    owned = set(bindings.values())
    _require(not owned & old.keys() and owned <= staged.keys() and owned <= final.keys()
             and all(staged[mid] == final[mid] for mid in owned),
             "Mapa Kalos não é novo na etapa ou mudou no índice final.")

    for key, filename in filenames.items():
        record = maps[key]
        actual = _bytes_digest(fragments[filename])
        _require(_mapping(record) and record.get("file") == filename
                 and record.get("sha256") == files.get(filename) == kalos_hashes[f"Data/{filename}"] == actual,
                 f"Mapa {key} diverge do manifesto ou do recibo.")
    spawn = maps[approved_claim.new_game_key].get("spawn")
    start = row.get("new_game")
    _require(type(spawn) in (list, tuple) and len(spawn) == 2
             and all(type(n) is int and n >= 0 for n in spawn)
             and type(start) is list and all(type(n) is int for n in start)
             and start == [bindings[approved_claim.new_game_key], *spawn],
             "Ponto inicial do manifesto e do recibo não coincide.")
    return {
        "schema": 1,
        "region": "KALOS",
        "channel": channel,
        "source_revision": approved_claim.source_revision,
        "status": "DETACHED_KALOS_MAP_EVIDENCE_ONLY",
        "verified_symbols": sorted(bindings),
        "stage_mapinfos_sha256": after,
        "final_mapinfos_sha256": last,
        "ready": False,
        "installed": False,
        "can_install": False,
        "runtime_auto_enabled": False,
    }
