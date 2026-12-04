"""Stage the two Bianca doors ONLY over the historical UR03 disposable Decades fixture."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import re
from shutil import which
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require, REGISTRY, CANDIDATE
from server.ruby_marshal import text, RubyObject
from stage import serialize
from unova_lab_windows_fieldwork import stage as stage_ur03
from windows_boot import DONOR
from unova_opening_stage import other_claims
from compile_sinnoh_playable_j04 import passable_point
from build_johto_events import EVENT_CLASSES, event_page, ruby
from un02_bianca_access import facade, EXTERIOR_DOOR, EXTERIOR_RETURN, TRAVEL
from un02_bianca_house_draft import materialize_from_fr_lg, FRLG_PINS, ARRIVAL, DOOR, PLAYER_SCENE
# Shared source pins; keep the lightweight mutation suite independent of Pillow.
ARCHIVE_BYTES = 155411292
FRLG_ROOT = "Essentials FRLG"
SIZES = {"Data/Map007.rxdata":11087,"Data/Tilesets.rxdata":138751,
         "Graphics/Tilesets/Interior general.png":134214}

CANDIDATE_ID, NUVEMA = 4078, 4002
ENTRY = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
NUVEMA_FILE = "Data/Map4002.rxdata"
PALETTE_NAME = b"BlueUnovaBiancaQA"
PALETTE_FILE = "Graphics/Tilesets/BlueUnovaBiancaQA.png"
CONFIG = "Data/blue-mapid-un02-bianca-doors.json"
SEVEN = set(range(4000,4007))
DONOR_URL = "https://github.com/HazyCrazy/Pokemon-Decades.git"

def plain_read(path, cap=16_000_000):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=cap,
            f"missing or oversized read-only input: {path.name}")
    return path.read_bytes()

def verify_snapshot(infos, file_ids, reservation_ids, referenced_ids):
    require(len(infos)==207 and set(infos)==file_ids, "UR03 stock index/files mismatch; integrated profile refused")
    require(not (SEVEN | {CANDIDATE_ID}) & file_ids, "Unova MapID physically occupied")
    require(CANDIDATE_ID not in reservation_ids, "house MapID already reserved")
    require(CANDIDATE_ID not in referenced_ids, "house MapID already referenced")

def static_transfer_targets(entries):
    found, variable = set(), 0
    for page in entries:
        for cmd in page.attrs["@list"]:
            if cmd.attrs["@code"] != 201:
                continue
            pars=cmd.attrs["@parameters"]
            require(len(pars)>=2 and pars[0] in (0,1) and type(pars[1]) is int, "malformed transfer")
            if pars[0]==0:
                found.add(pars[1])
            else:
                variable+=1
    return found,variable

def pbs_mentions_candidate(stock):
    # Only map-owning declarative PBS tables; never treat encounter quantities or text as ID claims.
    out=set()
    for path in (stock/"PBS").glob("*.txt"):
        name=path.name.lower()
        if not re.fullmatch(r"(?:map_metadata|map_connections|mapmetadata|mapconnections|encounters)(?:_[a-z0-9_]+)?\.txt",name):
            continue
        for row in plain_read(path).decode("utf-8-sig").splitlines():
            row=row.split("#",1)[0].strip()
            head=re.match(r"^\[\s*(\d+)\s*\]$",row)
            if head and int(head[1])==CANDIDATE_ID:
                out.add(path.name)
            if "connection" in name and row and not row.startswith("["):
                cells=[part.strip() for part in row.split(",")]
                if len(cells)==6 and any(cells[i]==str(CANDIDATE_ID) for i in (0,3)):
                    out.add(path.name)
            if "metadata" in name and re.match(r"^(?:HealingSpot|Respawn|Home|HomePosition)\s*=\s*4078\s*,",row,re.I):
                out.add(path.name)
    return sorted(out)

def inspect(stock):
    def git(*cmd):
        return subprocess.check_output(["git","-C",str(stock),*cmd],text=True,timeout=25).strip()
    require(git("rev-parse","HEAD")==DONOR and Path(git("rev-parse","--show-toplevel")).resolve(strict=True)==stock,
            "wrong UR03 donor checkout")
    require(not git("status","--porcelain","--untracked-files=all"), "UR03 stock checkout changed")
    data=stock/"Data"
    by_id={}
    for p in data.glob("Map[0-9]*.rxdata"):
        require(not p.is_symlink(), "symlink map refused")
        match=re.fullmatch(r"Map([0-9]{3,5})\.rxdata",p.name)
        require(match is not None, "noncanonical map filename")
        ident=int(match[1])
        require(ident not in by_id and f"Map{ident:03d}.rxdata"==p.name, "duplicate map file")
        by_id[ident]=p
    infos=loads(plain_read(stock/ENTRY))
    require(type(infos) is dict and all(type(i) is int and v.name=="RPG::MapInfo" for i,v in infos.items()),
            "invalid UR03 MapInfos")
    owner=json.loads((ROOT/REGISTRY).read_bytes())
    candidate=json.loads((ROOT/CANDIDATE).read_bytes())
    reserve={v["id"] for v in owner["maps"].values()} | {v["id"] for v in candidate["maps"]}
    files_ids=set(by_id)
    verify_snapshot(infos,files_ids,reserve,set())
    require(str(CANDIDATE_ID) not in json.dumps(owner["quarantine"]), "candidate in quarantine")
    refs=other_claims(stock)
    variable=0
    for number,path in sorted(by_id.items()):
        world=loads(plain_read(path))
        require(world.name=="RPG::Map" and type(world.attrs["@events"]) is dict,
                f"bad base map {number}")
        goals,dynamic=static_transfer_targets(p for e in world.attrs["@events"].values() for p in e.attrs["@pages"])
        refs |= goals
        variable+=dynamic
    common=loads(plain_read(data/"CommonEvents.rxdata"))
    _,common_variables=static_transfer_targets(e for e in common if e is not None)
    verify_snapshot(infos,files_ids,reserve,refs)
    require(not pbs_mentions_candidate(stock), "house MapID already declared in PBS")
    return {"source_commit":DONOR,"stock_maps":len(infos),"registry_records":len(reserve),
            "mapinfos_sha256":sha256(plain_read(stock/ENTRY)).hexdigest(),
            "variable_transfers_not_certified":variable+common_variables,"compiled_ruby_not_certified":True}

def touch(world, point, dest, landing, direction):
    events=world.attrs["@events"]
    require(not any((e.attrs["@x"],e.attrs["@y"])==point for e in events.values()),"door overlaps a native event")
    event_id=max(events,default=0)+1
    page=event_page(warp=(dest,*landing),touch=True)
    page.attrs["@list"][0].attrs["@parameters"][4]=direction
    events[event_id]=ruby("RPG::Event",id=event_id,name=b"UN02 Bianca QA door",x=point[0],y=point[1],pages=[page])
    return event_id

def stage_bianca(stock, scratch, read):
    evidence=inspect(stock)
    baseline,cfg=stage_ur03(stock,scratch/"ur03-control")
    require(set(cfg["ids"])==SEVEN and len(cfg["doors"])==12, "unexpected UR03 stage")
    infos=loads(baseline[ENTRY]); tiles=loads(baseline[TILESETS])
    require(len(infos)==214 and CANDIDATE_ID not in infos, "staged index collision")
    before=loads(baseline[NUVEMA_FILE])
    original,drawn=facade(geometry=True)
    require(before.attrs["@data"]==loads(original).attrs["@data"], "Nuvema pilot terrain drifted")
    original_events=deepcopy(before.attrs["@events"])
    nuvema=before
    nuvema.attrs["@data"]=loads(drawn).attrs["@data"]
    house=loads(materialize_from_fr_lg(read))
    frlg=loads(read("Data/Tilesets.rxdata"))
    palette=deepcopy(frlg[house.attrs["@tileset_id"]])
    # The map uses no autotiles and no donor panorama, fog or battleback.
    palette.attrs.update({"@name":PALETTE_NAME,"@tileset_name":PALETTE_NAME,
                          "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    require(not os.path.lexists(stock/PALETTE_FILE), "would replace a stock tileset image")
    house.attrs["@tileset_id"]=len(tiles)
    tiles.append(palette)
    for world,points in ((nuvema,(EXTERIOR_DOOR,EXTERIOR_RETURN)),(house,(ARRIVAL,DOOR,PLAYER_SCENE))):
        for p in points:
            passable_point(world,tiles,*p)
    require(not (set((e.attrs["@x"],e.attrs["@y"]) for e in original_events.values()) &
                 {EXTERIOR_DOOR,EXTERIOR_RETURN}), "return would start another Nuvema event")
    require(not ({EXTERIOR_DOOR,EXTERIOR_RETURN} & TRAVEL), "travel agent footprint overlap")
    enter=touch(nuvema,EXTERIOR_DOOR,CANDIDATE_ID,ARRIVAL,8)
    leave=touch(house,DOOR,NUVEMA,EXTERIOR_RETURN,2)
    require(all(nuvema.attrs["@events"][k]==v for k,v in original_events.items()), "old events changed")
    order=max(v.attrs["@order"] for v in infos.values())+1
    infos[CANDIDATE_ID]=ruby("RPG::MapInfo",name=b"[Unova QA] Casa da Bianca",parent_id=NUVEMA,order=order,
                            expanded=False,scroll_x=0,scroll_y=0)
    edges=[
        {"source":NUVEMA,"event":enter,"threshold":EXTERIOR_DOOR,"destination":CANDIDATE_ID,"arrival":ARRIVAL},
        {"source":CANDIDATE_ID,"event":leave,"threshold":DOOR,"destination":NUVEMA,"arrival":EXTERIOR_RETURN},
    ]
    files=dict(baseline)
    files.update({ENTRY:serialize(infos),TILESETS:serialize(tiles),NUVEMA_FILE:serialize(nuvema,EVENT_CLASSES),
                  f"Data/Map{CANDIDATE_ID}.rxdata":serialize(house,EVENT_CLASSES),PALETTE_FILE:read("Graphics/Tilesets/Interior general.png"),
                  CONFIG:json.dumps({"doors":edges,"nuvema_start":[NUVEMA,*EXTERIOR_RETURN],
                                     "prior_doors":cfg["doors"],"profile":"UN02_UR03_ISOLATED_ONLY"}).encode("ascii")})
    for data in edges:
        world=loads(files[f'Data/Map{data["source"]}.rxdata'])
        page=world.attrs["@events"][data["event"]].attrs["@pages"][0]
        cmd=page.attrs["@list"][0]
        require(page.attrs["@trigger"]==1 and cmd.attrs["@code"]==201 and
                cmd.attrs["@parameters"][:4]==[0,data["destination"],*data["arrival"]], "invalid serialized door")
    require({k for k in baseline if baseline[k]!=files[k]}=={ENTRY,TILESETS,NUVEMA_FILE},
            "UR03 files other than Nuvema/indices changed")
    require(all(loads(files[ENTRY])[k]==v for k,v in loads(baseline[ENTRY]).items()) and
            loads(files[TILESETS])[:-1]==loads(baseline[TILESETS]), "existing entries changed")
    return files,{**evidence,"candidate_test_mapid":CANDIDATE_ID,"before_maps":214,"after_maps":215,
                  "unchanged_other_opening_maps":6,"validated_existing_doors_preserved":12,"compiled_qa_doors":edges,
                  "tested_in_engine":False,"integrated_agent_profile_changed":False,"real_agent_regression_run":False,
                  "runtime_case_preparation_only":True,"can_install":False}

def unpack_source(archive, scratch):
    from hashlib import file_digest
    pkg=json.loads((ROOT/"data/regions/kanto-source.json").read_bytes())
    require(archive.is_file() and archive.stat().st_size==ARCHIVE_BYTES, "wrong original FRLG archive size")
    with archive.open("rb") as f:
        require(file_digest(f,"sha256").hexdigest()==pkg["sha256"], "wrong original FRLG archive hash")
    seven=which("7z") or which("7zz") or which("7z.exe")
    require(seven is not None,"7-Zip not found")
    folder=scratch/"frlg"
    subprocess.run([seven,"x",str(archive),f"-o{folder}","-bd","-bso0","-bsp0",
                    *(f"{FRLG_ROOT}/{p}" for p in FRLG_PINS)],timeout=120,check=True)
    paths={p:folder/FRLG_ROOT/p for p in FRLG_PINS}
    def read(rel):
        b=plain_read(paths[rel],SIZES[rel])
        require(len(b)==SIZES[rel] and sha256(b).hexdigest()==FRLG_PINS[rel],"FRLG member mismatch")
        return b
    return read

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock",type=Path)
    p.add_argument("archive",type=Path)
    ns=p.parse_args()
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "expected isolated Unova Actions branch")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=ns.stock.resolve(strict=True); archive=ns.archive.resolve(strict=True)
    require(base.parent==runner and base.name=="blue-un02-stock" and archive.parent==runner,
            "input is not the runner-owned disposable proof")
    with TemporaryDirectory(dir=runner,prefix="un02-bianca-stage-") as directory:
        scratch=Path(directory)
        _,result=stage_bianca(base,scratch,unpack_source(archive,scratch))
    print("UNOVA_UN02_BIANCA_TWO_DOORS_COMPILED_UR03_ISOLATED_ONLY",json.dumps(result,sort_keys=True))

if __name__=="__main__":
    main()
