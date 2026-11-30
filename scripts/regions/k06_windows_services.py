"""Add Celadon's store and interiors to the official Windows installation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import tempfile
from pathlib import Path

from audit import KANTO, ROOT, inventory, json_file, load, text
from audit_k06_celadon_services import summarize
from build_k06_celadon_services import CANDIDATES, STORE, stage_services
from ensure_source import prepare
from install_kanto import recorded_hashes, verify_installed
from k06_approach_migration import INSTALL, checked_file, managed_world_assembly, require_hashes, verify_native_graph
from pilot import EVENT_CLASSES, command
from stage import serialize
from server.ruby_marshal import RubyData, RubyObject
from scripts.android import source_update as journal
from scripts.android.update_client import safe_path

STAGE = "K06_CELADON_SERVICES"
FLAG = Path("data/regions/k06-services-release.json")
COMPILE = "Data/blue-compile-request.txt"
PLUGIN_CACHE = "Data/PluginScripts.rxdata"
RUNTIME_BACKUP = "k06-runtime"
RUNTIME_BASELINE = "windows-k06-runtime"
READY = "Data/blue-kanto-ready.txt"
RUNTIME = "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
REGION = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
RECEIPT = "Data/blue-kanto-k06-services.json"
EXPECTED_FLAG = {"schema":1,"stage":STAGE,"source_maps":list(CANDIDATES)}
REGISTRY = {"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
OWNED = {"PBS/map_metadata_kanto.txt","PBS/items_kanto.txt",RUNTIME}
BACKUP_K06 = "k06-approach"
BACKUP_SERVICES = "k06-services"


def activation_enabled(project):
    flag = project/FLAG
    if flag.is_symlink():
        raise ValueError("O catálogo de Celadon precisa ser um arquivo do projeto.")
    if not flag.exists():
        return False
    if json_file(flag) != EXPECTED_FLAG:
        raise ValueError("Catálogo de Celadon não corresponde aos quatro interiores verificados.")
    return True


def map_scope(base):
    if set(base) != json_file(KANTO)["maps"].keys() or len(set(base.values())) != 178:
        raise ValueError("O registro instalado deve preservar os 178 MapIDs publicados.")
    old = {f"Data/Map{base[str(sid)]:03}.rxdata" for sid in (114,*STORE)}
    new = {f"Data/Map{mid:03}.rxdata" for mid in CANDIDATES.values()}
    return old,new


def asset_paths(game, staged):
    paths = set()
    for folder,prefix in (("Tilesets","FRLG_Preview_"),("Autotiles","FRLG_Preview_"),
                          ("Characters","FRLG_Pilot_")):
        for asset in (staged/"Graphics"/folder).glob(prefix+"*.png"):
            rel = asset.relative_to(staged).as_posix()
            prior = journal.checked_row(game/rel)
            after = journal.checked_row(asset)
            if prior is None:
                paths.add(rel)
            elif after != prior:
                raise ValueError("O novo lote sobrescreveria um gráfico existente.")
    return paths


def canonical_door_commands(commands, *, legacy_fade=False):
    """Equate only the exact Essentials simple-transfer compiler expansion.

    Essentials 21.1 Compiler::MapsAndEvents adds sound, fade, wait and restore
    around a lone transfer and turns off its built-in fade. Retain every other
    command and transfer operand; a look-alike wrapper is not equivalent.
    """
    if not isinstance(commands,list):
        return commands
    if legacy_fade and len(commands)==2 and isinstance(commands[0],RubyObject):
        args = commands[0].attrs.get("@parameters")
        if (isinstance(args,list) and len(args)==6 and all(type(v) is int for v in args)
                and args[0]==0 and args[-1]==1 and commands==[command(201,*args),command(0)]):
            # These intact Gym/Center doors inherited the donor's fade bit.
            # The compiler replaces it irrespective of the original value.
            return [command(201,*args[:-1],0),command(0)]
    if len(commands)!=6:
        return commands
    transfer = commands[3]
    if not isinstance(transfer,RubyObject):
        return commands
    args = transfer.attrs.get("@parameters")
    if (not isinstance(args,list) or len(args)!=6 or any(type(v) is not int for v in args)
            or args[0]!=0 or args[-1]!=1):
        return commands
    audio = RubyObject("RPG::AudioFile",{"@name":b"Exit Door","@volume":80,"@pitch":100})
    black = RubyData("Tone",struct.pack("<4d",-255,-255,-255,0))
    clear = RubyData("Tone",struct.pack("<4d",0,0,0,0))
    if commands!=[command(250,audio),command(223,black,6),command(106,8),
                  command(201,*args),command(223,clear,6),command(0)]:
        return commands
    return [command(201,*args[:-1],0),command(0)]


def semantic_map_fields(path, *, legacy_fade_events=()):
    """Canonicalize Marshal ordering and the exact native door expansion."""
    def canonical(value, legacy_fade=False):
        if isinstance(value,RubyObject):
            fields = {k:canonical(v,legacy_fade) for k,v in sorted(value.attrs.items())}
            if value.name=="RPG::Event::Page" and "@list" in fields:
                original = fields["@list"]
                collapsed = canonical_door_commands(original,legacy_fade=legacy_fade)
                if collapsed is not original:
                    fields["@list"] = canonical(collapsed)
            return RubyObject(value.name,fields)
        if isinstance(value,dict):
            return {k:canonical(v,legacy_fade) for k,v in sorted(value.items())}
        if isinstance(value,list):
            return [canonical(v,legacy_fade) for v in value]
        return value
    native = load(path)
    if not isinstance(native,RubyObject) or native.name!="RPG::Map":
        raise ValueError("Objeto nativo de mapa inválido.")
    def fingerprint(value, legacy_fade=False):
        return hashlib.sha256(serialize(canonical(value,legacy_fade),EVENT_CLASSES)).hexdigest()
    fields = {key:fingerprint(value) for key,value in native.attrs.items() if key!="@events"}
    fields["@events"] = {str(eid): fingerprint(event,eid in legacy_fade_events)
                        for eid,event in native.attrs["@events"].items()}
    return fields


def verify_celadon_map(game, name, raw_hash, fields, *, legacy_fade_events=()):
    path = checked_file(game,name)
    if journal.digest(path)==raw_hash:
        return
    got = semantic_map_fields(path,legacy_fade_events=legacy_fade_events)
    if got!=fields:
        drift = sorted({*got,*fields},key=str)
        drift = [key for key in drift if got.get(key)!=fields.get(key)]
        if "@events" in drift:
            old,new = fields.get("@events",{}),got.get("@events",{})
            drift += [f"event:{eid}" for eid in sorted(old.keys()|new.keys()) if old.get(eid)!=new.get(eid)]
        raise ValueError(f"Campos nativos de Celadon não conferem: {name} ({', '.join(drift)})")


def registry_binding(game, extras, parent):
    """Bind new interiors to their native registry, not transient Marshal bytes.

    Essentials can rewrite the shared Tilesets container at regular boot.
    The updater appends to the exact prior container and proves that existing
    rows were preserved; later boots must preserve these four actual bindings.
    """
    infos, paths = inventory(game)
    tiles = load(checked_file(game,"Data/Tilesets.rxdata"))
    binding = {}
    for sid, mid in extras.items():
        info = infos[mid].attrs
        tile_id = load(paths[mid]).attrs["@tileset_id"]
        if not 0 < tile_id < len(tiles) or tiles[tile_id] is None or info["@parent_id"] != parent:
            raise ValueError("Registro nativo de tileset ou mapa de Celadon inválido.")
        tile = tiles[tile_id].attrs
        binding[sid] = {"map_id":mid,"title":text(info["@name"]),
                        "tile_id":tile_id,"sheet":text(tile["@tileset_name"]),
                        "autotiles":[text(raw) for raw in tile["@autotile_names"]]}
    return binding


def verify_services(game, proof=None):
    game = game.resolve()
    proof = proof or json_file(checked_file(game,INSTALL))
    mapping = proof.get("maps", {})
    extras = {str(sid):mid for sid,mid in CANDIDATES.items()}
    if (proof.get("schema") != 1 or proof.get("source") != "Essentials FRLG 21.1"
            or proof.get("content_stage") != STAGE
            or any(mapping.get(sid)!=mid for sid,mid in extras.items())):
        raise ValueError("Recibo final de instalação de Celadon inválido.")
    base = {sid:mid for sid,mid in mapping.items() if sid not in extras}
    map_scope(base)
    if len(set(mapping.values())) != 182:
        raise ValueError("Colisão de MapIDs no catálogo de Celadon.")
    details = json_file(checked_file(game,RECEIPT))
    if details.get("base_maps") != base or details.get("new_maps") != extras:
        raise ValueError("O recibo de Celadon não preserva o registro anterior.")
    infos,files = inventory(game)
    if not set(mapping.values()) <= (infos.keys()&files.keys()):
        raise ValueError("Mapas de Celadon ausentes no registro.")
    if registry_binding(game, extras, base["114"]) != details.get("native_registry"):
        raise ValueError("O motor mudou vínculos nativos dos quatro interiores de Celadon.")
    verify_native_graph(game,mapping={int(k):v for k,v in base.items()})
    if (checked_file(game,READY).read_text("ascii").strip()!=f"BLUE_KANTO_READY_V1,182,{base['7']}"
            or b"BlueKantoCeladonServices" not in checked_file(game,RUNTIME).read_bytes()):
        raise ValueError("Marcador nativo de Celadon não confere.")
    hashes = recorded_hashes(proof)
    expected = set(details["verified_paths"])
    owned_maps,added_maps = map_scope(base)
    if not (OWNED | owned_maps | added_maps | {REGION,READY}) <= expected or any(
            not safe_path(name) or name not in hashes for name in expected):
        raise ValueError("Escopo de verificação final inválido.")
    place = details.get("map_fields",{})
    if set(place)!=owned_maps|added_maps:
        raise ValueError("Recibo de mapas nativos de Celadon incompleto.")
    require_hashes(game, expected-REGISTRY-owned_maps-added_maps, hashes)
    city = f"Data/Map{base['114']:03}.rxdata"
    for rel in sorted(owned_maps|added_maps):
        verify_celadon_map(game,rel,hashes[rel],place[rel],
                           legacy_fade_events=(3,20) if rel==city else ())
    return {"maps":182,"stage":STAGE,"kanto_start":[base["7"],25,7]}


def refresh_runtime(game, before, proof, backup_home):
    """Refresh only the owned base pilot; preserve byte-for-byte K06 add-ons."""
    verify_services(game, proof)
    target = checked_file(game, RUNTIME)
    prior = target.read_bytes()
    prior_row = journal.manifest_row(target)
    if (hashlib.sha256(prior).hexdigest() != prior_row["sha256"]
            or prior_row["sha256"] != recorded_hashes(proof)[RUNTIME]):
        raise ValueError("O plugin de Kanto mudou durante a verificação.")

    source = (ROOT/"scripts/regions/KantoPilot.rb").read_bytes()
    field = (ROOT/"scripts/regions/KantoK04Field.rb").read_bytes()
    # K04 is the first companion appended by runtime_payload. Find its
    # complete leading two lines, not a bare module name shared by the pilot.
    signature = b"\n".join(field.replace(b"\r\n", b"\n").split(b"\n")[:2])
    anchors = [b"\n" + signature.replace(b"\n", eol) + eol for eol in (b"\n", b"\r\n")]
    if sum(prior.count(anchor) for anchor in anchors) != 1:
        raise ValueError("O início dos módulos anexados de Kanto não pôde ser verificado.")
    offset = max(prior.find(anchor) for anchor in anchors)
    old_base = prior[:offset].replace(b"\r\n", b"\n")
    if old_base == source.replace(b"\r\n", b"\n"):
        return False
    # Refuse a hand-assembled or unexpected pilot rather than replace it.
    if not old_base.startswith(b"#") or b"\nmodule BlueKantoPilot\n" not in old_base:
        raise ValueError("O plugin instalado não contém o piloto base reconhecido.")
    body = source + prior[offset:]
    stamp = {**proof, "installed_sha256": {**proof["installed_sha256"],
                                           RUNTIME: hashlib.sha256(body).hexdigest()}}
    work = ROOT/".blue-work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="k06-runtime-", dir=work) as folder:
        stage = Path(folder).resolve()
        changes, bases = {}, {}
        for rel, data, old in ((RUNTIME, body, prior_row),
                               (COMPILE, b"compile", journal.checked_row(game/COMPILE))):
            path = stage/rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            row = journal.manifest_row(path)
            if row != old:
                changes[rel], bases[rel] = row, old
        cache = journal.checked_row(game/PLUGIN_CACHE)
        removed = ()
        if cache is not None:
            bases[PLUGIN_CACHE] = cache
            removed = (PLUGIN_CACHE,)
        journal.commit_local(game,stage,changes,json.dumps(stamp,sort_keys=True).encode("utf8"),
            backup_home/RUNTIME_BACKUP,verify=lambda path:verify_services(path,stamp),
            before_marker=before,baseline=RUNTIME_BASELINE,record_marker=INSTALL,
            before_files=bases,removed=removed)
    return True


def recover(game, backup_home):
    if not (game/journal.RECOVERY_FILE).exists():
        return
    with journal.update_lock(game):
        data = journal.recovery_plan(game,record_marker=INSTALL)
        if data is not None:
            lane = data.get("baseline")
            if lane not in {"windows-k05", "windows-k06-approach", RUNTIME_BASELINE}:
                raise ValueError("Recibo de recuperação não pertence ao instalador de Kanto.")
            backup = {"windows-k05":BACKUP_K06, "windows-k06-approach":BACKUP_SERVICES,
                      RUNTIME_BASELINE:RUNTIME_BACKUP}[lane]
            journal.recover_under_lock(game,backup_home/backup,data,record_marker=INSTALL)


def install(game):
    game = game.resolve()
    if (game!=(ROOT/"game").resolve() or not activation_enabled(ROOT)
            or not (os.name=="nt" or managed_world_assembly(ROOT,game))):
        raise ValueError("Instalação de Celadon não habilitada nesta pasta gerenciada.")
    backup_home = ROOT/".blue-backups"
    backup_home.mkdir(exist_ok=True)
    recover(game,backup_home)
    before = checked_file(game,INSTALL).read_bytes()
    proof = json.loads(before)
    if proof.get("content_stage")==STAGE:
        changed = refresh_runtime(game,before,proof,backup_home)
        print("KANTO_K06_RUNTIME_REFRESHED_OK" if changed else
              "KANTO_K06_WINDOWS_CELADON_CURRENT_OK",flush=True)
        return changed
    if proof.get("content_stage")!="K06_APPROACH" or verify_installed(game)["maps"]!=178:
        raise ValueError("Instale a passagem de Celadon antes da loja.")
    old_maps,new_maps = map_scope(proof["maps"])
    old_hash = recorded_hashes(proof)
    require_hashes(game, old_maps|OWNED, old_hash)
    prior_registry = {rel:journal.checked_row(game/rel) for rel in REGISTRY}
    if None in prior_registry.values():
        raise ValueError("Registro nativo principal ausente.")
    source = prepare()
    with tempfile.TemporaryDirectory(prefix="k06-services-",dir=ROOT/".blue-work") as work:
        stage = Path(work).resolve()/"game"
        witness = stage_services(source,game,stage,summarize(source,json_file(KANTO)),windows_product=True)
        (stage/REGION).write_bytes((ROOT/"scripts/battle_polish/RegionStart.rb").read_bytes())
        paths = old_maps|new_maps|OWNED|REGISTRY|asset_paths(game,stage)|{REGION,READY}
        details = {"schema":1,"stage":STAGE,"base_maps":proof["maps"],
                   "new_maps":{str(k):v for k,v in CANDIDATES.items()},"verified_paths":sorted(paths),
                   "unchanged_old_map_count":witness["unrelated_maps_byte_identical"]}
        details["native_registry"] = registry_binding(stage, details["new_maps"], proof["maps"]["114"])
        city = f"Data/Map{proof['maps']['114']:03}.rxdata"
        details["map_fields"] = {
            rel:semantic_map_fields(checked_file(stage,rel),legacy_fade_events=(3,20) if rel==city else ())
            for rel in sorted(old_maps|new_maps)
        }
        (stage/RECEIPT).write_text(json.dumps(details,sort_keys=True)+"\n",encoding="utf8")
        (stage/COMPILE).write_bytes(b"compile")
        if any(not safe_path(name) for name in paths):
            raise ValueError("Caminho fora do inventário de Celadon.")
        stamp = json_file(stage/INSTALL)
        stamp["content_stage"] = STAGE
        new_rows = {name:journal.manifest_row(checked_file(stage,name)) for name in paths}
        updated_hashes = {**old_hash, **{name:row["sha256"] for name,row in new_rows.items()}}
        stamp["installed_sha256"] = updated_hashes
        changes,bases = {},{}
        for rel in sorted(paths|{COMPILE,RECEIPT}):
            row = new_rows.get(rel) or journal.manifest_row(checked_file(stage,rel))
            old = journal.checked_row(game/rel)
            if rel in old_maps|OWNED and (old is None or old["sha256"] != old_hash[rel]):
                raise ValueError("O registro anterior mudou durante a montagem.")
            if rel in REGISTRY and old!=prior_registry[rel]:
                raise ValueError("O registro nativo mudou durante a montagem.")
            if rel in new_maps|{RECEIPT} and old is not None:
                raise ValueError("Celadon não sobrescreve mapas ou recibos desconhecidos.")
            if row!=old:
                changes[rel],bases[rel] = row,old
        journal.commit_local(game,stage,changes,json.dumps(stamp,sort_keys=True).encode("utf8"),
            backup_home/BACKUP_SERVICES,verify=lambda path:verify_services(path,stamp),
            before_marker=before,baseline="windows-k06-approach",record_marker=INSTALL,before_files=bases)
    print("KANTO_K06_WINDOWS_CELADON_OVERLAY_OK",flush=True)
    return True


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game",required=True,type=Path)
    p.add_argument("--verify",action="store_true")
    a = p.parse_args()
    if a.verify:
        print(json.dumps(verify_services(a.game)))
    else:
        install(a.game)
