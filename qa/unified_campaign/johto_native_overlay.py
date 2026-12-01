"""Reviewed New Bark overlay for a NEW disposable QA copy only, never a shared game."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import stat

from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_sprout_entry as sprout
from qa.unified_campaign import johto_violet_corridor as violet
from qa.unified_campaign import johto_violet_gym as gym
from qa.unified_campaign import johto_route32_gate as route32
from server.ruby_marshal import RubyObject, loads

SYSTEM = "Data/System.rxdata"
INFOS = "Data/MapInfos.rxdata"
TILES = "Data/Tilesets.rxdata"
CONNECTIONS = "PBS/map_connections.txt"
METADATA = "PBS/map_metadata.txt"
FILE = re.compile(r"Map(\d{3})\.rxdata\Z")
STAGED_EDGE = re.compile(r"(\d+),(North|South|East|West),(\d+),(\d+),(North|South|East|West),(\d+)\Z")
PNG = re.compile(r"Graphics/(Tilesets|Autotiles)/(?:BLUE_JOHTO_PREVIEW_[A-Za-z0-9 ()_-]+|BLUE_JOHTO_ELM_INSIDE)\.png\Z")
METADATA_ID = re.compile(r"(?m)^\s*\[(\d+)\]")
QA_PROTECTIONS = ("Kanto pilot.json", "Hoenn pilot.json", "Johto pilot.json",
                  "Data/blue-johto-install.json", "Data/blue-johto-main-install.json",
                  "Data/blue-kanto-install.json", "Data/blue-sinnoh-shared.txt",
                  "Data/blue-hoenn-install.json")
NATIVE_SYSTEM_CLASSES = {"RPG::System","RPG::System::Words","RPG::System::TestBattler"}
REQUIRE = opening.require
BED, HOME, TOWN, LAB = "JOHTO_NEW_BARK_PLAYER_HOME_2F", "JOHTO_NEW_BARK_PLAYER_HOME_1F", "JOHTO_NEW_BARK_TOWN", "JOHTO_NEW_BARK_ELM_LAB"
ROUTE, CITY = "JOHTO_ROUTE_29", "JOHTO_CHERRYGROVE_CITY"
R30, R31 = "JOHTO_ROUTE_30", "JOHTO_ROUTE_31"
JOURNEY = (BED, HOME, TOWN, LAB, TOWN, HOME, BED)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(root, relative, *, optional=False, limit=32_000_000):
    REQUIRE(type(relative) is str and not any(c in relative for c in ("\\",":")) and
            all(part not in {"", ".", ".."} for part in relative.split("/")),
            "Caminho não canônico.")
    loc = root.joinpath(relative)
    parent = loc.parent
    if optional and not parent.exists():
        source.safe_cache(root)
        return None
    source.safe_cache(parent)
    try:
        info = loc.lstat()
    except FileNotFoundError:
        if optional:
            return None
        raise
    REQUIRE(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            not getattr(info,"st_file_attributes",0)&0x400 and info.st_size <= limit,
            "Arquivo não regular ou maior que limite de QA: "+str(relative))
    return loc.read_bytes()


def scratch_ids(old_ids, observed):
    old_ids = tuple(sorted(old_ids))
    REQUIRE(len(old_ids)==77 and len(set(old_ids))==77, "Espera-se 77 mapas únicos na prévia.")
    ids = [i for i in range(800,1000) if i not in observed and i not in old_ids]
    REQUIRE(len(ids)>=77, "Não há IDs temporários suficientes no runner.")
    return dict(zip(old_ids,ids))


def collect_transfers(value):
    if isinstance(value, RubyObject):
        a = value.attrs
        if value.name=="RPG::EventCommand" and a.get("@code")==201:
            args = a.get("@parameters")
            if isinstance(args,list) and len(args)>=4 and args[0]==0 and type(args[1]) is int:
                yield args[1]
        for child in a.values():
            yield from collect_transfers(child)
    elif isinstance(value, list):
        for child in value:
            yield from collect_transfers(child)
    elif isinstance(value,dict):
        for child in value.values():
            yield from collect_transfers(child)


def native_claims(game, infos):
    observed = set(infos)
    data = source.safe_cache(game/"Data")
    for p in data.iterdir():
        if re.fullmatch(r"map\d+\.rxdata",p.name,re.I):
            m = FILE.fullmatch(p.name)
            REQUIRE(m is not None,"Nome físico de mapa fora do formato canônico.")
            observed.add(int(m[1]))
            raw = read(game,"Data/"+p.name)
            observed.update(collect_transfers(loads(raw)))
    common = read(game,"Data/CommonEvents.rxdata",optional=True)
    if common:
        observed.update(collect_transfers(loads(common)))
    sys = loads(read(game,SYSTEM))
    REQUIRE(isinstance(sys,RubyObject) and sys.name=="RPG::System","System.rxdata incompatível.")
    observed.update(n for k,n in sys.attrs.items() if k.endswith("map_id") and type(n) is int)
    for name in ("Data/map_connections.dat","Data/map_metadata.dat","Data/metadata.dat"):
        raw = read(game,name,optional=True)
        if raw:
            rows = loads(raw)
            if name.endswith("/map_connections.dat"):
                REQUIRE(isinstance(rows,list) and all(isinstance(r,list) and len(r)==6 for r in rows),
                        "Conexões nativas compiladas inválidas.")
                observed.update(r[i] for r in rows for i in (0,3) if type(r[i]) is int)
            elif isinstance(rows,dict):
                if name.endswith("/map_metadata.dat"):
                    observed.update(x for x in rows if type(x) is int)
                for obj in rows.values():
                    if not isinstance(obj,RubyObject):
                        continue
                    for key in ("@home","@home_position","@healing_spot","@respawn"):
                        v=obj.attrs.get(key)
                        if isinstance(v,list) and v and type(v[0]) is int:
                            observed.add(v[0])
            else:
                raise ValueError("Metadados nativos compilados inválidos.")
    for path in (METADATA,"PBS/metadata.txt"):
        raw = read(game,path,optional=True)
        if raw:
            for line in raw.decode("utf-8-sig").splitlines():
                line=line.split("#",1)[0].strip()
                if path==METADATA:
                    if match:=METADATA_ID.match(line):
                        observed.add(int(match[1]))
                if match:=re.match(r"^(?:Home|HealingSpot)\s*=\s*(\d+)\s*,",line,re.I):
                    observed.add(int(match[1]))
    raw=read(game,CONNECTIONS,optional=True) or b""
    for line in raw.decode("utf-8-sig").splitlines():
        line=line.split("#",1)[0].strip()
        if not line:
            continue
        cols=line.split(",")
        REQUIRE(len(cols)==6 and cols[0].strip().isdigit() and cols[3].strip().isdigit(),
                "Conexão PBS nativa incompatível.")
        observed.update((int(cols[0]),int(cols[3])))
    return observed


def validate_stage(game, stage):
    preview.ensure_base(game)
    for rel in QA_PROTECTIONS:
        f=game/rel
        REQUIRE(not f.exists() and not f.is_symlink(),"Não aceita campanha integrada ou piloto anterior.")
    receipt=json.loads(read(stage,"opening-receipt.json"))
    meta=json.loads(read(stage,"johto-stage.json"))
    REQUIRE(receipt.get("status")=="AUTHORED_OPENING_STRUCTURAL_PREVIEW_NOT_PLAYABLE"
            and receipt.get("can_install") is False and receipt.get("tested_in_game") is False
            and receipt.get("sandbox_preview_ids_only") is True and receipt.get("total_authored_warps")==8
            and receipt.get("source_archive_sha256")==source.SHA256
            and receipt.get("decades_commit")==preview.BASE_REV
            and meta.get("status")=="BLUE_OPENING_PREVIEW_ONLY_NOT_PLAYABLE"
            and meta.get("can_install") is False and meta.get("tested_in_game") is False
            and meta.get("native_mapinfos_sha256")==preview.BASE_HASHES["MapInfos.rxdata"]
            and meta.get("native_tilesets_sha256")==preview.BASE_HASHES["Tilesets.rxdata"]
            and meta.get("source_archive_sha256")==source.SHA256,
            "A abertura não corresponde ao formato/à base fixados do #465.")
    rows=meta["maps"]
    ids={x["symbol"]:x["destination_id"] for x in rows}
    REQUIRE(len(rows)==len(ids)==len(set(ids.values()))==77
            and all(type(n) is int and 600<=n<=999 for n in ids.values())
            and all(x.get("events_imported")==0 for x in rows)
            and {x.get("source_id") for x in rows}=={None,*range(79,153)}
            and {x["symbol"] for x in rows if x["source_id"] is None}==set(opening.ROOMS)
            and {BED,HOME,TOWN,LAB,ROUTE,CITY}<=ids.keys(), "Mapa de origem inesperado ou duplicado.")
    return ids


def build(game, stage, source_pbs, *, project=preview.PROJECT):
    ids=validate_stage(game,stage)
    event_tools=opening.gate.tools(project)
    event_classes, _, _, _, serialize, _=event_tools
    baseline_infos=loads(read(game,INFOS)); baseline_tiles=loads(read(game,TILES))
    infos=loads(read(stage,INFOS)); tiles=loads(read(stage,TILES))
    REQUIRE(type(baseline_infos) is type(infos) is dict and type(tiles) is type(baseline_tiles) is list,
            "Índices ou tilesets inválidos.")
    REQUIRE(set(infos)-set(baseline_infos)==set(ids.values()) and
            all(infos.get(mid)==r for mid,r in baseline_infos.items()) and
            tiles[:len(baseline_tiles)]==baseline_tiles and len(tiles)>len(baseline_tiles),
            "A prévia alterou MapInfos ou Tilesets nativos.")
    observed=native_claims(game,baseline_infos)
    mapping=scratch_ids(ids.values(),observed)
    runtime={k:mapping[v] for k,v in ids.items()}
    merged=dict(baseline_infos)
    for old,new in mapping.items():
        item=copy.deepcopy(infos[old])
        REQUIRE(isinstance(item,RubyObject) and item.name=="RPG::MapInfo","MapInfo de Johto inválido.")
        parent=item.attrs.get("@parent_id",0)
        REQUIRE(parent==0 or parent in mapping,"Pai do mapa escapa do overlay de QA.")
        item.attrs["@parent_id"]=mapping.get(parent,0)
        merged[new]=item
    payload={INFOS:serialize(merged),TILES:read(stage,TILES)}
    graphic=set()
    for path in (stage/"Graphics").rglob("*"):
        if path.is_dir() and not path.is_symlink():
            continue
        rel=path.relative_to(stage).as_posix()
        REQUIRE(PNG.fullmatch(rel) and rel.casefold() not in graphic,"Gráfico inesperado na abertura.")
        graphic.add(rel.casefold())
        raw=read(stage,rel,limit=2_000_000)
        REQUIRE(raw.startswith(b"\x89PNG\r\n\x1a\n"),"Gráfico de QA não é PNG.")
        payload[rel]=raw
    REQUIRE(len(graphic)==15,"Esperavam-se os 14 gráficos de prévia e o tileset do laboratório.")

    doors=[]; all_slots=set()
    for symbol, old in ids.items():
        w=loads(read(stage,f"Data/Map{old:03d}.rxdata"))
        REQUIRE(isinstance(w,RubyObject) and w.name=="RPG::Map","Mapa da abertura incompatível.")
        a=w.attrs
        REQUIRE(len(baseline_tiles)<=a["@tileset_id"]<len(tiles) and
                not a.get("@autoplay_bgm") and not a.get("@autoplay_bgs") and
                isinstance(a.get("@events"),dict),"Mapa usa áudio/tileset inesperado.")
        for mid,e in a["@events"].items():
            ea=e.attrs; pages=ea["@pages"]
            slot=(old,ea["@x"],ea["@y"])
            REQUIRE(type(mid) is int and mid>0 and ea["@id"]==mid and slot not in all_slots and
                    0<=slot[1]<a["@width"] and 0<=slot[2]<a["@height"] and len(pages)==1,
                    "Evento inválido na prévia.")
            all_slots.add(slot)
            pg=pages[0].attrs; ops=[cmd.attrs for cmd in pg["@list"]]
            REQUIRE(pg["@trigger"]==1 and pg["@through"] is True and
                    pg["@graphic"].attrs["@character_name"]==b"" and
                    [x.get("@code") for x in ops]==[201,0],"Abertura contém script ou evento inesperado.")
            p=ops[0]["@parameters"]
            REQUIRE(len(p)==6 and all(type(x) is int for x in p) and p[0]==0 and p[1] in mapping,
                    "Transferência sairia do namespace descartável.")
            destination=next(k for k,id_ in ids.items() if id_==p[1])
            doors.append({"source":runtime[symbol],"event":mid,"threshold":list(slot[1:]),
                          "destination":runtime[destination],"arrival":p[2:4]})
            p[1]=runtime[destination]
        payload[f"Data/Map{runtime[symbol]:03d}.rxdata"]=serialize(w,event_classes)
    pairs={(x["source"],x["destination"]):x for x in doors}
    expected={(runtime[a],runtime[b]) for a,b in list(zip(JOURNEY,JOURNEY[1:]))+[(ROUTE,CITY),(CITY,ROUTE)]}
    REQUIRE(len(doors)==len(pairs)==8 and pairs.keys()==expected,"Grafo dos oito warps mudou.")
    route_doors=[pairs[(runtime[ROUTE],runtime[CITY])], pairs[(runtime[CITY],runtime[ROUTE])]]
    REQUIRE([(d["threshold"],d["arrival"]) for d in route_doors]==
            [([13,12],[73,24]),([74,24],[14,12])],
            "O posto da Rota 29 mudou desde a geometria auditada.")
    blocked={(d["source"],*d["threshold"]) for d in doors}
    for d in doors:
        ref=(d["destination"],*d["arrival"])
        tw=loads(payload[f"Data/Map{ref[0]:03d}.rxdata"]).attrs
        REQUIRE(ref not in blocked and 0<=ref[1]<tw["@width"] and 0<=ref[2]<tw["@height"],
                "A chegada é inválida ou aciona outro warp.")

    pbs=[]
    for line in source_pbs.splitlines():
        if not line.strip():
            continue
        match=STAGED_EDGE.fullmatch(line)
        REQUIRE(match is not None,"Borda canônica de Johto incompatível.")
        a,d,x,b,e,y=match.groups()
        REQUIRE(int(a) in mapping and int(b) in mapping,"Borda escapa da prévia.")
        pbs.append(f"{mapping[int(a)]},{d},{x},{mapping[int(b)]},{e},{y}")
    REQUIRE(len(pbs)==len(set(pbs))==42 and
            {f"{runtime[TOWN]},West,13,{runtime[ROUTE]},East,0",
             f"{runtime[CITY]},North,21,{runtime[R30]},South,0",
             f"{runtime[R31]},South,22,{runtime[R30]},North,0"}<=set(pbs),
            "Inventário do PBS de prévia mudou.")
    violet_ids={runtime[violet.ROUTE],runtime[violet.VIOLET]}
    REQUIRE(not any({int(line.split(",")[i]) for i in (0,3)}==violet_ids for line in pbs),
            "A fonte já tem borda da Rota 31 para Violet; exige nova auditoria.")
    extension, violet_edge=violet.prepare(payload,runtime,event_tools)
    for asset in (sprout.INSIDE_GRAPHIC,"Graphics/Autotiles/water2.png",
                  "Graphics/Autotiles/Waterfall2.png","Graphics/Autotiles/Tall Grass.png"):
        REQUIRE(sha(read(game,asset))==opening.ASSETS[asset],"Ativo da Torre diverge do Decades fixado.")
    tower=sprout.room_slot(observed|set(ids.values())|set(mapping.values()))
    sprout_proof=sprout.stage(payload,merged,runtime[HOME],runtime[violet.VIOLET],tower,extension,
                             event_tools,project)
    REQUIRE(sha(read(game,gym.SPRITE_PATH))==gym.SPRITE_SHA,
            "Sprite Falkner não corresponde ao Decades fixado.")
    gym_id=sprout.room_slot(observed|set(ids.values())|set(mapping.values())|{tower})
    gym_proof=gym.stage(payload,merged,runtime[HOME],runtime[violet.VIOLET],gym_id,event_tools,project,game)
    gate_proof,pbs=route32.mount(payload,runtime,pbs,event_tools)
    REQUIRE(len(pbs)==41,"Somente a borda que ignora Zephyr deve ficar suspensa.")
    def append(path,rows):
        existing=read(game,path,optional=True) or b""
        existing.decode("utf-8-sig")
        return existing+(b"\n" if existing and not existing.endswith(b"\n") else b"")+(
            "# Johto Windows QA only\n"+"\n".join(rows)+"\n").encode("utf-8")
    payload[CONNECTIONS]=append(CONNECTIONS,[*pbs,violet_edge])
    title={BED:"New Bark - Bedroom",HOME:"New Bark - Home",TOWN:"New Bark Town",
           LAB:"Elm Laboratory",ROUTE:"Route 29",CITY:"Cherrygrove City",R30:"Route 30",R31:"Route 31",
           violet.VIOLET:"Violet City",route32.ROUTE:"Route 32"}
    payload[METADATA]=append(METADATA,[f"[{runtime[symbol]:03d}]\nName = {name}"+(
        "\nOutdoor = true" if symbol in {TOWN,ROUTE,CITY,R30,R31,violet.VIOLET,route32.ROUTE} else "")
        for symbol,name in title.items()]+[f"[{tower:03d}]\nName = Sprout Tower 1F",
                                           f"[{gym_id:03d}]\nName = Violet Gym"])

    system=loads(read(game,SYSTEM))
    spawn=[runtime[BED],6,7]
    REQUIRE(tuple(spawn) not in blocked,"Spawn no gatilho.")
    system.attrs.update(zip(("@start_map_id","@start_x","@start_y"),spawn))
    payload[SYSTEM]=serialize(system,NATIVE_SYSTEM_CLASSES)
    expected_previous={}
    for rel in payload:
        old=read(game,rel,optional=True)
        REQUIRE(old is None or rel in {INFOS,TILES,SYSTEM,CONNECTIONS,METADATA},
                "Destino de mapa ou gráfico de QA já existente.")
        expected_previous[rel]=sha(old) if old is not None else None
    scenario={"spawn":spawn, "doors":[pairs[(runtime[a],runtime[b])] for a,b in zip(JOURNEY,JOURNEY[1:])],
              "r29":{"spawn":[runtime[ROUTE],83,14], "city":[runtime[CITY],52,24],
                     "doors":route_doors},
              "r30":[[runtime[CITY],44,0],[runtime[R30],23,60],[runtime[R30],22,0],
                     [runtime[R31],44,62],[runtime[R31],44,59]],
              "violet":extension,
              "sprout":sprout_proof,
              "gym":gym_proof,
              "route32":gate_proof,
              "map_ids":{k:runtime[k] for k in (*title,"JOHTO_WHITEPORT_TOWN","JOHTO_ROUTE_33","JOHTO_UNION_CAVE")},
              "runtime_ids_only":True,
              "preserved_connections":len(pbs),"authored_warps":len(doors)}
    return payload,expected_previous,scenario


def apply_to_copy(base, target, payload, old_hashes):
    """Two-pass check; only a separately created game tree may receive a patch."""
    REQUIRE(source.safe_cache(base)!=source.safe_cache(target) and target.name=="native-game"
            and target.parent==base.parent and target.parent.name.startswith("blue-johto-native-"),
            "O alvo precisa ser outra cópia do runner, não o jogo de origem.")
    fixed={INFOS,TILES,SYSTEM,CONNECTIONS,METADATA}
    REQUIRE(set(payload)==set(old_hashes) and fixed<=payload.keys() and
            all(rel in fixed|gym.PBS_FILES or re.fullmatch(r"Data/Map[89]\d{2}\.rxdata",rel) or PNG.fullmatch(rel)
                for rel in payload) and
            all(old_hashes[rel] is None for rel in payload.keys()-fixed),
            "Contrato do overlay incompleto ou fora da allowlist.")
    for rel, expected in old_hashes.items():
        raw=read(target,rel,optional=True)
        REQUIRE((sha(raw) if raw is not None else None)==expected,"Alvo alterado antes do overlay: "+rel)
    for rel, raw in payload.items():
        f=target/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb" if old_hashes[rel] is None else "wb") as stream:
            stream.write(raw)
