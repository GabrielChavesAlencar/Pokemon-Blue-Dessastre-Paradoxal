"""Stage exact POCO preview geometry only; never activate its Android loaders.

The installed PC may omit Alola/Galar or already use their IDs. Reject the
whole delta on any collision. Kalos source inventory can run independently.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
from tarfile import open as tar_open
from tempfile import TemporaryDirectory

from .poco_decades_graphics import (
    ARCHIVE, MANIFEST_SHA256, append_roles, atlas, digest, loads, ordinary, read, require,
    serialize, set_slot, tab,
)

ANDROID_13_TAR = "ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
IDS = (6010, 6027, 7000, 7001, 7011)
MAPS = {i:f"Data/Map{i}.rxdata" for i in IDS}
GALAR_EDGES = [[7000,b"N",32,7011,b"S",14],[7011,b"N",17,7001,b"S",16]]
KALOS = {5074:b"LAVERRE_CENTRO",5076:b"LAVERRE_ENTRADA",5112:b"R07_LESTE",
         5113:b"R07_OESTE",5114:b"R08_ALTA",5115:b"R08_BAIXA",5123:b"R14"}
KALOS_SHA = {
    5074:"580128009f026d386cad3a32555ad58b6cc4dc73463fa97abd7d3440874354a7",
    5076:"deece06ab567f88ddf61c865e0218b092816cb79020f67696821aba089755593",
    5112:"46a67899c217bd8d20af1f4d9b676c6f497b3e3d732da94ab4adac5fb8019281",
    5113:"802ba86f5016aab6c55dc2cc7e7fbf5a46ec59cc387e590b7bb5134c59804f5c",
    5114:"431059edf2305dbc522882366d98dcc757796616beb431385a4f0b14fe9eb106",
    5115:"f5f2d9bc3c64e9ce24951e390759876337962d4cc79411a57000c64f069e03bb",
    5123:"c60fcb2ade4f0066cdc79949c746d80ac8e657c7e822a54b3dfd0a76831b3745",
}
GALAR_GRAPHICS = tuple(f"Graphics/Tilesets/QA_Galar_Peer_{i}.png" for i in (7000,7001,7011))
ALOLA_GRAPHICS = tuple(f"Graphics/Characters/AlolaV01{x}Kanto.png" for x in ("ItemBall","Meowth","Mom"))
ALOLA_SUPPORT = tuple("Data/"+x for x in (
    "alola-primary-v01-6010-zones.csv","alola_primary_v01_native_zones.rb",
    "alola_starter_delivery.rb","alola_starter_event.rb","alola_starter_transaction.rb",
))
MOBILE_HANDLERS = ("Data/blue-alola-shared-android.rb","Data/blue-galar-android-preview.rb")
CUES = "Data/blue-mapid-poco-av/AudioCues.rb"
R7_GRASS = "Graphics/Tilesets/Blue_R07_Poco_Grass_5112.png"
KALOS_PBS = tuple(f"Data/blue-mapid-kalos-xy-stage/encounters_{e}.txt" for e in "xy")
PREVIEW_ROLES = {
    6010:(28,b"FRLG_Preview_Outside",(68,65)),
    6027:(29,b"FRLG_Preview_Interior general",(22,16)),
    7000:(258,b"QA_Galar_Peer_7000",(51,33)),
    7001:(260,b"QA_Galar_Peer_7001",(56,47)),
    7011:(259,b"QA_Galar_Peer_7011",(30,26)),
}
NATIVE_TABLES = ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/map_connections.dat")


def read13(archive_root):
    tarpath = ordinary(archive_root / "mapid-poco-20261213.tar.gz")
    manifest = json.loads(read(archive_root,"manifest.json",200_000))
    require(tarpath.stat().st_size == 1_858_310 and digest(tarpath.read_bytes()) == ANDROID_13_TAR
            and manifest["artifact"]["sha256"] == ANDROID_13_TAR, "13 December Android tar hash mismatch")
    files = (*NATIVE_TABLES,*MAPS.values(),*GALAR_GRAPHICS,*ALOLA_GRAPHICS,*ALOLA_SUPPORT,*MOBILE_HANDLERS,
             "Data/Map5115.rxdata")
    result = {}
    with tar_open(tarpath,"r:gz") as archive:
        for member in archive:
            if member.name not in files:
                continue
            record = manifest["files"][member.name]
            require(member.name not in result and member.isfile() and member.size == record["bytes"] <= 4_000_000,
                    f"invalid tar entry: {member.name}")
            raw = archive.extractfile(member).read()
            require(digest(raw) == record["sha256"], f"archive content hash mismatch: {member.name}")
            result[member.name] = raw
    require(result.keys() == set(files), "incomplete source preview scope")
    return result


def read14(archive_root):
    raw = read(archive_root,"manifest.json",200_000)
    require(digest(raw) == MANIFEST_SHA256, "14 December source manifest hash mismatch")
    manifest = json.loads(raw)["overlay_sha256"]
    entries = (CUES,R7_GRASS,*KALOS_PBS,"Data/blue-poco-kalos-repair/Repair.rb",
               "Data/blue-mapid-poco-av/Encounters.rb","Data/blue-mapid-poco-av/Audio.rb")
    result = {}
    for rel in entries:
        result[rel] = read(archive_root,f"overlay/{rel}",4_000_000)
        require(digest(result[rel]) == manifest[rel], f"latest archive content hash mismatch: {rel}")
    return result


def geometry(game, mid, role):
    raw = game[MAPS[mid]]
    m = loads(raw)
    a = m.attrs
    orig_id, expected_name, size = PREVIEW_ROLES[mid]
    require(m.name == "RPG::Map" and a["@tileset_id"] == orig_id and
            role.name == "RPG::Tileset" and role.attrs["@id"] == orig_id and
            role.attrs["@tileset_name"] == expected_name and (a["@width"],a["@height"]) == size,
            f"wrong preview owner or native dimensions: {mid}")
    shape,cells=tab(a["@data"])
    require(shape == (3,*size,3), f"invalid map data dimensions: {mid}")
    if mid >= 7000:
        require(a["@events"] == {}, f"unexpected content beyond Galar preview: {mid}")
    return m, cells


def parse_audio(raw, map_index):
    lines = raw.decode("ascii").splitlines()
    def lookup(name):
        found, = [line.split("={",1)[1].removesuffix("}.freeze").removesuffix("}") for line in lines
                  if line.startswith("  "+name+"={")]
        return found
    field_body, size_body, wild_body = [lookup(k) for k in ("FIELD","FILES","WILD")]
    field = {int(m):key for m,key in re.findall(r'(\d+)=>"(\w+)"\.freeze',field_body)}
    size = {key:int(val) for key,val in re.findall(r'"(\w+)"=>(\d+)',size_body)}
    wild = {int(m):[a,b] for m,a,b in re.findall(r'(\d+)=>\["(\w+)"\.freeze,"(\w+)"\.freeze\]\.freeze',wild_body)}
    require(len(field) == 130 and len(wild) == 50 and len(size) == 47 and (field.keys() | wild.keys()) <= map_index.keys()
            and (set(field.values()) | {k for v in wild.values() for k in v}) <= size.keys(), "unexpected audio assignment census")
    return {"field":{i:{"cue":key,"phone_name":map_index[i].attrs["@name"].decode()} for i,key in field.items()},
            "wild_battle_victory":wild,"expected_ogg_bytes":size,"bytes_only_not_archive_sha":True,
            "path_prefix":"Audio/BGM/BlueMapIDOriginal20261214/",
            "preserve":["map-scoped custom/mute","explicit nextBattleBGM and nextBattleVictoryBGM","global explicit mute"]}


def kalos_inventory(source, later, windows=None):
    references = loads(source["Data/MapInfos.rxdata"])
    roles = loads(source["Data/Tilesets.rxdata"])
    maps = {}
    for i,name in KALOS.items():
        require(references[i].attrs["@name"] == name, f"conflicting phone MapInfo {i}")
        key = f"Data/Map{i}.rxdata"
        actual = None
        if windows and (windows/key).is_file():
            actual = digest(read(windows,key))
        archived = digest(source[key]) if key in source else None
        expected = KALOS_SHA.get(i)
        if archived and expected:
            require(archived == expected, f"old archive has a different repair base for {i}")
        maps[i] = {"name":name.decode(),"base_archive_sha":archived,"phone_repair_base_sha":expected,
                   "windows_sha":actual,"matches_exact_repair":bool(actual and expected and actual == expected)}
    extras = {
        "role_232_atlas":digest(later[R7_GRASS]),
        "role_232_name":roles[232].attrs["@tileset_name"].decode(),
        "role_233_name":roles[233].attrs["@tileset_name"].decode(),
        "role_234_name":roles[234].attrs["@tileset_name"].decode(),
        "route7_new_tile":{"id":456,"passages":64,"priorities":0,"terrain_tags":2,
                           "east_points":[[x,y] for y in range(14,17) for x in range(8,12)]},
        "route8_item":{"scope":"Map5115 action at (10,22), self switch A only after receipt",
                       "id":9781,"symbol":"KALOSTM19","move":"ROOST","required_seed":"KALOSTM94"},
        "route8_blockers":["Cyllage requires native fossil/three Team Flare flags; do not bypass",
                           "preserve native Surf edges/shore and test both directions"],
        "laverre_transfers":[[5074,17,24,5076,12,1],[5076,12,17,5123,24,1]],
        "laverre_guard":"unconditional native event 1 and passable two-row apron; IDs 9751–9754 free",
        "new_map_ids":[],
        "encounter_blocks":{},
    }
    for rel, e in zip(KALOS_PBS,"xy",strict=True):
        chunks = {}
        for mid,txt in re.findall(r'^\[(\d+)\]([^\[]*)',later[rel].decode("ascii"),re.M):
            if int(mid) not in {5112,5113,5114,5115}:
                continue
            chunks[mid]=f"[{mid}]" + txt.rstrip() + "\n"
        require(set(chunks)=={"5112","5113","5114","5115"},f"missing exact {e.upper()} route source rows")
        extras["encounter_blocks"][e]=chunks
    return {"maps":maps,"repair":extras,"audio":parse_audio(later[CUES],references)}


def stage_previews(source, later, windows, output):
    windows = ordinary(windows)
    output = ordinary(output.parent) / output.name
    require(not os.path.lexists(output) and not output.is_relative_to(windows), "unsafe stage output")
    w_index,w_tiles,w_edges = (read(windows,r) for r in NATIVE_TABLES)
    pristine, win_roles, edges = map(loads,(w_index,w_tiles,w_edges))
    mobile_index, mobile_roles, mobile_edges = (loads(source[r]) for r in NATIVE_TABLES)
    require(isinstance(pristine,dict) and isinstance(win_roles,list) and isinstance(edges,list),
            "noncanonical native registries")
    require(set(IDS).isdisjoint(pristine) and not any(os.path.lexists(windows/p) for p in MAPS.values()),
            "one or more preview MapIDs are already owned on Windows")
    addition = [c for c in mobile_edges if c[0] in IDS or c[3] in IDS]
    require(addition == GALAR_EDGES and not any(c[0] in IDS or c[3] in IDS for c in edges),
            "preview connections would overwrite or attach to another region")
    new_index = deepcopy(pristine)
    next_order = max((p.attrs["@order"] for p in pristine.values()),default=0)+1
    roles = []
    writes = {}
    bindings = {}
    for mid in IDS:
        slot = PREVIEW_ROLES[mid][0]
        donor_role = mobile_roles[slot]
        raw = source[MAPS[mid]]
        m,cells = geometry(source,mid,donor_role)
        if mid >= 7000:
            path = f"Graphics/Tilesets/QA_Galar_Peer_{mid}.png"
            picture = atlas(source[path],8192)
            require(not os.path.lexists(windows/path) and not any(role and
                    role.attrs["@tileset_name"] == donor_role.attrs["@tileset_name"] for role in win_roles),
                    f"existing Galar role/bank would be replaced: {mid}")
            require(all(t<384+picture.height//32*8 for t in cells),f"bad atlas crop: {mid}")
            if mid == 7011:
                from_archive = re.search(rb"GALAR_CELLS = (\[\[.*?\]\])\.to_h",later["Data/blue-mapid-poco-av/Encounters.rb"],re.S)
                expected = {tuple(c) for c in json.loads(from_archive.group(1))}
                _,tt=tab(donor_role.attrs["@terrain_tags"])
                w,h=30,26
                actual = {(x,y) for y in range(h) for x in range(w)
                          if 10 in [tt[cells[z*w*h+y*w+x]] for z in range(3)]}
                require(actual == expected and len(actual)==42, "Galar published grass census differs")
            assigned = len(win_roles)+len(roles)
            newrole = deepcopy(donor_role)
            newrole.attrs["@id"] = assigned
            roles.append(newrole)
            writes[path]=(None,source[path])
        else:
            authority={k:v for k,v in donor_role.attrs.items() if k!="@id"}
            possible=[i for i,t in enumerate(win_roles) if t and
                      {"@id":i,**authority}==t.attrs]
            require(slot in possible or len(possible)==1,
                    f"exact Windows FRLG equivalent role absent or ambiguous: {mid}")
            assigned=slot if slot in possible else possible[0]
        bindings[mid]={"phone_role":slot,"windows_role":assigned}
        info=deepcopy(mobile_index[mid])
        require(info.attrs["@parent_id"]==0, f"preview parent outside scope: {mid}")
        info.attrs["@order"]=next_order
        next_order+=1
        new_index[mid]=info
        writes[MAPS[mid]]=(None,set_slot(raw,assigned))
    for path in ALOLA_GRAPHICS:
        if os.path.lexists(windows/path):
            require(read(windows,path)==source[path],f"Alola graphic instead belongs to existing content: {path}")
        else:
            writes[path]=(None,source[path])
    writes[NATIVE_TABLES[0]]=(digest(w_index),serialize(new_index))
    writes[NATIVE_TABLES[1]]=(digest(w_tiles),append_roles(w_tiles,win_roles,roles))
    writes[NATIVE_TABLES[2]]=(digest(w_edges),serialize(edges+addition))
    manifest={"source":ARCHIVE,"activation":False,"native_test":False,"title_npc_not_wired":True,
              "maps":bindings,"expected_index_count":len(new_index),
              "files":{key:{"before_sha256":old,"after_sha256":digest(raw)} for key,(old,raw) in sorted(writes.items())},
              "still_require":["compare Alola stock graphics bytes against source when available",
                               "namespaced preview runtime, physical travel, title, save fences and encounter tests"]}
    with TemporaryDirectory(prefix=".poco-preview-",dir=output.parent) as tmp:
        safe=Path(tmp)/"verified"
        for rel,(_,raw) in writes.items():
            out=safe/"overlay"/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(raw)
        # These are implementation references/QA fixtures, never runnable payload paths.
        for rel in (*ALOLA_SUPPORT,*MOBILE_HANDLERS):
            out=safe/"reference"/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(source[rel])
        for rel in ("Data/blue-mapid-poco-av/Encounters.rb", "Data/blue-mapid-poco-av/Audio.rb", CUES):
            out=safe/"reference"/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(later[rel])
        (safe/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf8")
        require(not os.path.lexists(output),"output appeared during sample validation")
        os.rename(safe,output)
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive13",required=True,type=Path)
    parser.add_argument("--archive14",required=True,type=Path)
    parser.add_argument("--windows",type=Path)
    parser.add_argument("--stage-previews",type=Path)
    arguments=parser.parse_args()
    src=read13(ordinary(arguments.archive13))
    latest=read14(ordinary(arguments.archive14))
    win=ordinary(arguments.windows) if arguments.windows else None
    if arguments.stage_previews:
        require(win is not None,"Windows disposable input must be provided")
        print(json.dumps(stage_previews(src,latest,win,arguments.stage_previews),sort_keys=True))
    else:
        print(json.dumps(kalos_inventory(src,latest,win),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
