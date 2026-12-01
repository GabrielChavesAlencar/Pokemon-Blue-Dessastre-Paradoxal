"""Independent Windows stock Decades scenario; directly verified original donors."""
from collections import Counter, deque
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import zlib

from server.ruby_marshal import loads,text
from kalos_opening_bundle import (
    EVENT_CLASSES,event_page,native_map,opening_layouts,ports_for,ruby,serialize,
)
from kalos_opening_terrain import INDOOR
import kalos_connecting as connection
import kalos_ambrette as ambrette
import kalos_glittering as glittering
from runtime import ruby_literal

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=json.loads((HERE/"windows_sources.json").read_bytes())
STOCK=SOURCE["upstream_commit"]
HEX={
    "Data/MapInfos.rxdata":"cfc4878d93b9ad81d3c4ba574de51d433a09757e36685e1c26cf125439380343",
    "Data/Tilesets.rxdata":"a5f590c673f011be5854db206b4d54dfd08d541ee2cebed064bacd9537be7be8",
    "Data/Scripts.rxdata":"45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda",
    "Data/PluginScripts.rxdata":"3b41c20bf000fe6103af8bdd6ae929a74698858ff3c080aa305c99b8a5db7d7a",
    "Data/map_metadata.dat":"761dfe5e33f78f51e76a1a44b3bfbd8b73020b8a00f39b91a3b6be214458aed6",
    "Data/encounters.dat":"40b8e5428799d4157ad4c96d88d762a70bbd8d07d0c9221342cd13699b9a8548",
    "Data/map_connections.dat":"9140c85f1b09e03f67249bac40beb16b5b512b8915f702f44937b9011ff7205d",
}
SPRITE="NPC_XY_Scientist_Man"
CANONICAL_TEXT=("Game.ini","mkxp.json")
GIT_BLOBS={"Game.exe":"3f9b0654963334e033f59d34a42d52b12135feeb",
           "Game.ini":"b4897f4aa4391c5b0be7c0b2a7e1e886b6192722",
           "mkxp.json":"b50725fb13f5ecd1833ea76c216644053931d200",
           "RGSS104E.dll":"f7a93d01ffdd225021c053e176216c09009d8935",
           "Data/items.dat":"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
           "Data/species.dat":"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",
           f"Graphics/Characters/{SPRITE}.png":"5efb9c97c95b1dd456c684522e469102555de6fb"}
ROLES={5:"Outside",7:"Interior general",36:"Caves"}
GALLERY="CINTILANTE_GALERIA"
LOWER="CINTILANTE_ESCAVACAO"
LAB="LAB_FOSSEIS"
TOWN="AMBRETTE"
CHECKPOINT="CENTRO"
TRANSFERS=(GALLERY,"R09",TOWN,LAB,TOWN)
VISITED=(LOWER,GALLERY,"R09",TOWN,LAB)
EDGES={edge for a,b in zip(VISITED,VISITED[1:]) for edge in ((a,b),(b,a))}
SCOPE=tuple(sorted((*VISITED,CHECKPOINT)))
START=(10,19)
DIR={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb",
         "KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb")
REGIONS_RUBY="scripts/battle_polish/Regions.rb"
REGION_REGISTRY="site/public/data/regions.json"
PROOF="KALOS_WINDOWS_STOCK_FOSSIL_OK:SAME_BAG_JAW_CAVE_TO_LAB_TYRUNT20_ONCE"
SLOT=re.compile(r"Map([0-9]+)\.rxdata",re.I)
PE=b"MZ"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def git_blob(raw):
    return sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()


def read(root,name):
    root=Path(root)
    p=root
    for part in Path(name).parts:
        need(part not in (".","..") and not Path(part).is_absolute(),"Unsafe relative input")
        p/=part
        st=p.lstat()
        need(not p.is_symlink() and not (getattr(st,"st_file_attributes",0)&0x400),"Unsafe input reparse point")
    need(p.is_file() and 0<p.stat().st_size<=32*1024*1024,f"Malformed input {name}")
    return p.read_bytes()


def git_raw(game,*args):
    return subprocess.run(["git","-C",str(game),*args],stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,check=True).stdout


def region_data(project):
    # Only the real registry and its pure Ruby-literal formatter, not a
    # regional install, menu activation, integration or any launch helper.
    catalog=json.loads(read(project,REGION_REGISTRY).decode("utf-8-sig"))
    kalos=catalog.get("regions",{}).get("KALOS",{})
    need(catalog.get("version")==1 and "KALOS" in catalog.get("circuit",()) and
         kalos.get("status")=="planned" and "BUG" in kalos.get("milestones",()),
         "Actual regional registry no longer matches the isolated Kalos BUG proof")
    return ("module BlueRegionData\n"
            f"  REGISTRY = {ruby_literal(catalog)}\n"
            "  DECADES_VERIFIED = false\nend\n").encode("ascii")


def canonical_configs(game,revision=STOCK,expected=None):
    """Mount only two known stock text blobs from the verified Git object DB."""
    pins=GIT_BLOBS if expected is None else expected
    need(git_raw(game,"rev-parse","--verify","HEAD").decode("ascii").strip()==revision,
         "Stock Git checkout is not the pinned commit")
    planned=[]
    for name in CANONICAL_TEXT:
        object_id=git_raw(game,"rev-parse","--verify",f"{revision}:{name}").decode("ascii").strip()
        need(object_id==pins[name],f"Pinned Git tree entry mismatch for {name}")
        canonical=git_raw(game,"cat-file","blob",object_id)
        need(git_blob(canonical)==object_id,f"Corrupt canonical Git blob {name}")
        checkout=read(game,name)
        if canonical!=checkout:
            need(b"\r" not in canonical and checkout==canonical.replace(b"\n",b"\r\n"),
                 f"Pinned checkout {name} is neither canonical nor its exact CRLF representation "
                 f"(checkout {len(checkout)} bytes/blob {git_blob(checkout)}; "
                 f"Git {len(canonical)} bytes/blob {object_id})")
            planned.append((name,canonical))
        print(f"WINDOWS_STOCK_CONFIG {name}: Git={len(canonical)}/{object_id}; "
              f"checkout={len(checkout)}/{git_blob(checkout)}; "
              f"checkout_crlf={canonical!=checkout}",flush=True)
    # Verify both files before touching this fresh detached runner checkout.
    # Do not apply a repository-wide attribute override or line ending rewrite.
    for name,canonical in planned:
        (game/name).write_bytes(canonical)
        need(git_blob(read(game,name))==pins[name],f"Canonical {name} did not persist")


def checked_stock(game):
    for path,wanted in HEX.items():
        need(sha(read(game,path))==wanted,f"Unexpected pinned stock file {path}")
    for path,wanted in GIT_BLOBS.items():
        raw=read(game,path)
        need(git_blob(raw)==wanted,f"Unexpected pinned stock blob {path}")
    need(read(game,"Game.exe").startswith(PE),"Expected original Windows PE")


def palettes(source,old_tiles):
    """Append exactly three clones with unique image names; return data only."""
    defs=loads(read(source,"Data/Tilesets.rxdata"))
    old_ids=set(i for i,entry in enumerate(old_tiles) if entry is not None)
    original_bytes=read(source,"Data/Tilesets.rxdata")
    need(SOURCE["author_files"]["Data/Tilesets.rxdata"]==[len(original_bytes),sha(original_bytes)],"FRLG tables not pinned")
    for path in SOURCE["author_files"]:
        b=read(source,path)
        need(SOURCE["author_files"][path]==[len(b),sha(b)],f"Unverified original asset {path}")
    new=old_tiles.copy()
    entries,graphics={},{}
    for role,name in ROLES.items():
        donor=loads(read(source,f"Data/Map{role:03d}.rxdata"))
        need(donor.name=="RPG::Map","Wrong source donor class")
        orig=defs[donor.attrs["@tileset_id"]]
        need(orig.name=="RPG::Tileset" and text(orig.attrs["@tileset_name"])==name,"Wrong original native palette")
        clone=deepcopy(orig)
        attrs=clone.attrs
        need(all(not text(attrs[key]) for key in ("@panorama_name","@fog_name","@battleback_name")),
             "Unexpected additional palette assets")
        def clone_graphic(directory,graphic):
            if not graphic:
                return b""
            png=f"Graphics/{directory}/{graphic}.png"
            need(png in SOURCE["author_files"],f"Unlisted dependency {png}")
            raw=read(source,png)
            need(raw[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR","Wrong graphical source")
            target=f"QA_Kalos_Win_{graphic}"
            graphics[f"Graphics/{directory}/{target}.png"]=raw
            return target.encode("ascii")
        cloned_id=len(new)
        need(cloned_id not in old_ids,"Native palette ID collision")
        attrs["@id"]=cloned_id
        attrs["@name"]=f"QA Kalos {name}".encode("ascii")
        attrs["@tileset_name"]=clone_graphic("Tilesets",name)
        attrs["@autotile_names"]=[clone_graphic("Autotiles",text(a)) for a in attrs["@autotile_names"]]
        new.append(clone)
        raw=read(source,f"Graphics/Tilesets/{name}.png")
        w,h=struct.unpack_from(">II",raw,16)
        need(w==256 and h>0 and h%32==0,"Bad palette art bounds")
        known={v for (v,) in struct.iter_unpack("<H",donor.attrs["@data"].data[20:])}
        entries[str(role)]=(cloned_id,attrs["@passages"].data,384+8*(h//32),known,sha(raw),attrs["@terrain_tags"])
    need(new[:len(old_tiles)]==old_tiles and len(new)==len(old_tiles)+3,"Original palettes overwritten")
    return entries,graphics,serialize(new)


def compiled_map_refs(game):
    data=loads(read(game,"Data/map_metadata.dat"))
    need(isinstance(data,dict) and all(type(k) is int for k in data),"Native Metadata schema changed")
    refs=set(data)
    for row in data.values():
        need(row.name=="GameData::MapMetadata","Unknown installed metadata field layout")
        dive=row.attrs["@dive_map_id"]
        tele=row.attrs["@teleport_destination"]
        need(dive is None or type(dive) is int,"Wrong native dive map reference")
        need(tele is None or (isinstance(tele,list) and len(tele)==3 and type(tele[0]) is int),
             "Wrong native checkpoint reference")
        if dive is not None:
            refs.add(dive)
        if tele is not None:
            refs.add(tele[0])
    encounters=loads(read(game,"Data/encounters.dat"))
    need(isinstance(encounters,dict) and all(re.fullmatch(r"[0-9]+_[0-9]+",k) for k in encounters),
         "Unknown compiled encounter reference")
    refs.update(int(k.split("_",1)[0]) for k in encounters)
    need(loads(read(game,"Data/map_connections.dat"))==[],"New stock connection graph is not supported")
    return refs


def aliases(index,files,reserved=()):
    known={int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}
    need(set(index)<=known,"Original indexed map missing")
    free=sorted(set(range(1,442))-set(index)-known-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No quarantined aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def walk(start,target,ground):
    need(start in ground and target in ground,"Authored path endpoint not walkable")
    seen={start:()}
    todo=deque([start])
    while todo:
        x,y=pos=todo.popleft()
        if pos==target:
            return seen[pos]
        for command in (2,4,6,8):
            dx,dy=DIR[command]
            end=(x+dx,y+dy)
            if end in ground and end not in seen:
                seen[end]=seen[pos]+((pos,command),)
                todo.append(end)
    raise ValueError("Authored path not connected")


def dir_for(pos,target):
    return next(d for d,(dx,dy) in DIR.items() if target==(pos[0]+dx,pos[1]+dy))


def geometry(source,sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==6,"Expected six quarantined Windows maps")
    layouts=opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True)
    tiles=loads(read(source,"Data/Tilesets.rxdata"))
    maps,links,ground,actors={},{},{},{}
    for area in SCOPE:
        spec=layouts[area]
        if area in (LOWER,GALLERY):
            spec=connection.adapt_cave(source,{"36":36},tiles,spec,read)
            need(set(v for row in spec["local_tile_slots"] for v in row)=={(610,0),(513,0)},"Original cave palette drift")
        obj,dry=native_map(spec,sheets[spec["kanto_map_role"]])
        portals=ports_for(area,layouts,dry)
        for p in portals:
            target=p["target"]
            if (area,target) not in EDGES:
                continue  # This detached proof has no other installed exits.
            page=event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target)==glittering.GATE:
                glittering.apply_gate(page)
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=b"QA original passage",pages=[page])
            links[area,target]=p
        records=ambrette.bind_events(obj,area,dry,portals,SPRITE)
        records+=glittering.bind_events(obj,area,dry,portals,SPRITE)
        actors[area]={r["event"]:tuple(r["tile"]) for r in records}
        blocked={tuple(p["trigger"]) for p in portals}-{tuple(p["trigger"]) for (a,_),p in links.items() if a==area}
        # Strengthen the unused boundaries in the fixture without moving any
        # production tiles: never step on half-mounted/cross-region doors.
        ground[area]=dry-blocked-{tuple(p["trigger"]) for p in portals}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,EVENT_CLASSES)
    need(set(links)==EDGES and len(maps)==6 and tuple(links[GALLERY,LOWER]["arrival"])==START,"Incomplete authentic corridor")
    area,at=LOWER,START
    rows=[]
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in walk(at,to,ground[area]))
        at=to
    def action(event,sequence):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in DIR.values():
            pos=(x+dx,y+dy)
            if pos in ground[area]:
                try:
                    candidates.append((len(walk(at,pos,ground[area])),pos))
                except ValueError:
                    continue
        need(candidates,"Authored scientist unreachable")
        move(min(candidates)[1])
        rows.extend((op,ids[area],*at,event,dir_for(at,(x,y))) for op in sequence)
    for i,dest in enumerate(TRANSFERS):
        if i==0:
            action(803,"RX")
        if i==4:
            action(701,"DLS")
        p=links[area,dest]
        move(tuple(p["standing"]))
        rows.append(("T",ids[area],*at,p["event"],dir_for(at,tuple(p["trigger"])),ids[dest],*p["arrival"],p["arrival_direction"]))
        area,at=dest,tuple(p["arrival"])
    counts=dict(Counter(r[0] for r in rows))
    need(counts=={"W":153,"T":5,"R":1,"X":1,"D":1,"L":1,"S":1} and
        (area,at)==(TOWN,(18,8)),"Unexpected Windows itinerary")
    return maps,rows


HOOK=r"""    begin
      load "Data/fossil-windows-qa.rb"
      KalosFossilRoundtripWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/fossil-windows-error.txt", errors.join("\nCAUSE: "))
      exit! 1
    end
    exit
"""


def patch_scripts(raw):
    all_scripts=loads(raw)
    need(isinstance(all_scripts,list) and all(isinstance(row,list) and len(row)==3 and
         type(row[0]) is int and isinstance(row[1],bytes) and isinstance(row[2],bytes) for row in all_scripts),
         "Unexpected stock Scripts.rxdata structure")
    indexes=[i for i,row in enumerate(all_scripts) if row[1]==b"Main"]
    need(len(indexes)==1,"Main is missing or duplicated")
    i=indexes[0]
    old=zlib.decompress(all_scripts[i][2]).decode("utf-8")
    eol="\r\n" if "\r\n" in old else "\n"
    pivot="    Game.set_up_system"+eol
    need(old.count(pivot)==1,"Stock Windows entry point changed")
    result=all_scripts.copy()
    id,name,_=result[i]
    result[i]=[id,name,zlib.compress(old.replace(pivot,pivot+HOOK.replace("\n",eol)).encode("utf-8"))]
    out=serialize(result)
    dec=loads(out)
    need(all(dec[k]==row for k,row in enumerate(all_scripts) if k!=i),"Unrelated stock script changed")
    return out


def extract(archive,unpack,seven):
    meta=SOURCE["frlg_archive"]
    need(archive.is_file() and archive.stat().st_size==meta["size"] and sha(archive.read_bytes())==meta["sha256"],
         "Original art archive not exact")
    unpack.mkdir()
    # No archive executable/script is ever extracted.
    options=[f"Essentials FRLG/{p}" for p in SOURCE["author_files"]]
    subprocess.run([str(seven),"x",str(archive),f"-o{unpack}",*options,"-y","-bd"],check=True)
    return unpack/"Essentials FRLG"


def stage(game,archive,seven,unpack,result):
    need(os.name=="nt" and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted","Hosted Windows only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game,archive,seven=game.resolve(strict=True),archive.resolve(strict=True),seven.resolve(strict=True)
    need(game==temp/"Kalos-Windows-Stock" and result.absolute()==temp/"Kalos-Windows-QA-result" and
         unpack.absolute()==temp/"Kalos-Windows-FRLG-inert" and archive==temp/"Kalos-Windows-FRLG.rar",
         "Incorrect anonymous Windows scratch roots")
    canonical_configs(game)
    checked_stock(game)
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=palettes(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(source,sheets,ids)
    updated=index.copy()
    max_order=max(v.attrs["@order"] for v in index.values())
    for addition,(symbol,idx) in enumerate(ids.items(),1):
        updated[idx]=ruby("RPG::MapInfo",name=f"QA Kalos {symbol}".encode("ascii"),parent_id=0,
                          order=max_order+addition,expanded=False,scroll_x=0,scroll_y=0)
    packed=serialize(updated)
    restored=loads(packed)
    need(set(restored)-set(index)==set(ids.values()) and all(restored[k]==v for k,v in index.items()),"Stock MapInfos damaged")
    result.mkdir()
    for path,body in graphics.items():
        with (game/path).open("xb") as f:
            f.write(body)
    for filename,body in maps.items():
        with (data/filename).open("xb") as f:
            f.write(body)
    for filename in RUNTIME:
        with (data/filename).open("xb") as f:
            f.write(read(ROOT,f"scripts/regions/{filename}"))
    for filename,source in (("RegionsData.rb",region_data(ROOT)),("Regions.rb",read(ROOT,REGIONS_RUBY))):
        with (data/filename).open("xb") as f:
            f.write(source)
    with (data/"fossil-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_fossil.rb"))
    with (data/"fossil-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"fossil-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Fossil QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
