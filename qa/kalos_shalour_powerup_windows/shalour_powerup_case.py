"""Detached namespaced Shalour Power-Up Punch delivery, hosted Windows only."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import zlib

import shalour_tower_case as source_tower
import route_case as r
import kalos_geosenge as geo
import kalos_reflection as ref
import kalos_shalour_gym as gym
import kalos_shalour_tower as tower

w=r.w
HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
RUNTIME=(*r.RUNTIME,geo.RUNTIME,ref.RUNTIME,gym.RUNTIME,tower.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
TOWN,RINK,ARENA="SHALOUR","GINASIO_SHALOUR","ARENA_SHALOUR"
SCOPE=(RINK,ARENA)
START=(14,22)
PROOF="KALOS_WINDOWS_SHALOUR_POWERUP_NATIVE_OK:NATIVE_LEADER_WIN_NAMESPACED_ITEM_ONCE_STOCK_UNCHANGED_ROLLBACK"


def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def leader_fragments(base):
    full=gym.fragments(base)
    headers=(b"[BLUE_KALOS_SHALOUR_LEADER]",b"[BLUE_KALOS_SHALOUR_LEADER,Korrina,0]")
    picked={}
    for path,head in zip(gym.PBS_NAMES,headers,strict=True):
        chunks=re.split(rb"(?m)(?=^\[)",full[path])
        rows=[body for body in chunks if body.splitlines() and body.splitlines()[0]==head]
        need(len(rows)==1,"Missing, duplicated, or wrong authored Korrina gym roster")
        picked[path]=rows[0]
    return picked


ITEM_KEY="BLUE_KALOS_TM98_POWERUPPUNCH"
ORIGINAL_GYM_BLOB="04f532e3384387650b7a729b2da66aed8824d847"
MAP_RE=re.compile(r"Map[0-9]{3}\.rxdata")


def reward_retarget(raw):
    need(w.git_blob(raw)==ORIGINAL_GYM_BLOB,"Authored Shalour reward Ruby changed")
    original,=re.findall(rb"(?ms)^  def self\.claim_tm\(local\).*?^  end(?:\r?\n)",raw)
    expected=(b"GameData::Item.try_get(:TM98)",b"pbReceiveItem(:TM98)")
    need(original.count(b":TM98")==2 and all(original.count(s)==1 for s in expected),
         "Expected precisely two native claim lookups")
    adjusted=original.replace(b":TM98",b":"+ITEM_KEY.encode("ascii"))
    need(adjusted.replace(b":"+ITEM_KEY.encode("ascii"),b":TM98")==original,
         "Extra reward rewrite detected")
    return b"# Detached method only.\nmodule BlueKalosShalourGym\n"+adjusted+b"end\n"


def stock_tm98_digest(game):
    item=loads(read(game,"Data/items.dat")).get("TM98")
    need(item and item.attrs.get("@move")=="ROCKSMASH","Stock TM98 mapping changed")
    def encode(obj):
        if isinstance(obj,bytes):
            return {"bytes":obj.hex()}
        if isinstance(obj,list):
            return [encode(x) for x in obj]
        if isinstance(obj,dict):
            return {k:encode(v) for k,v in sorted(obj.items())}
        need(obj is None or type(obj) in (str,bool,int),"Unknown native TM98 record shape")
        return obj
    return sha256(json.dumps(encode(item.attrs),sort_keys=True).encode("ascii")).hexdigest()


def protected_inventory(game):
    data=game/"Data"
    actual=[p.name for p in data.iterdir() if MAP_RE.fullmatch(p.name)]
    need(len(actual)==207,"Expected exact Windows stock map inventory")
    paths=["Data/items.dat",*(f"Data/{name}" for name in sorted(actual))]
    return {name:sha256(read(game,name)).hexdigest() for name in paths}


def verify_protected(game,manifest):
    need(len(manifest)==208 and set(manifest)==
         {"Data/items.dat",*(n for n in manifest if MAP_RE.fullmatch(n.removeprefix("Data/")) and n.startswith("Data/"))},
         "Malformed inventory preservation proof")
    for path,digest in manifest.items():
        need(re.fullmatch(r"[0-9a-f]{64}",digest) and
             sha256(read(game,path)).hexdigest()==digest,"Outside-QA protected file changed: "+path)


def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong detached rink–arena scope")
    layouts=w.opening_layouts(shalour_gym_mode=True)
    maps,links,ground,actors={},{},{},{}
    for area in SCOPE:
        spec=layouts[area]
        obj,dry=w.native_map(spec,sheets[spec["kanto_map_role"]])
        ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target) in gym.GATES:
                gym.gate(page,gym.GATES[(area,target)][0])
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        ref.bind(obj,area,dry,ports,w.SPRITE)
        gym.bind(obj,area,dry,ports,w.SPRITE)
        actors[area]={k:(e.attrs["@x"],e.attrs["@y"]) for k,e in obj.attrs["@events"].items()}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(RINK,ARENA):(2,(14,2),[9,13]),(ARENA,RINK):(1,(9,14),[14,3])}
    need({k:(p["event"],p["trigger"],p["arrival"]) for k,p in links.items()}==expected and
         actors[ARENA][1501]==(9,4),"Authored Shalour Korrina challenge or arena moved")
    rows=[]
    area,at=RINK,START
    def move(dest):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,dest,ground[area]))
        at=dest
    def portal(dest,p,op="T"):
        nonlocal area,at
        move(tuple(p["standing"]))
        rows.append((op,ids[area],*at,p["event"],w.dir_for(at,tuple(p["trigger"])),
                     ids[dest],*p["arrival"],p["arrival_direction"]))
        if op=="T":
            area,at=dest,tuple(p["arrival"])
    def act(event,standing,op):
        move(standing)
        face=w.dir_for(at,actors[area][event])
        rows.append((op,ids[area],*at,event,face))
    portal(ARENA,links[RINK,ARENA],"D")
    portal(ARENA,links[RINK,ARENA])
    act(1501,(9,5),"N")
    act(1501,(9,5),"F")
    act(1501,(9,5),"R")
    portal(RINK,links[ARENA,RINK])
    move(START)
    need((area,at)==(RINK,START),"Wrong native return")
    return maps,rows

HOOK=r"""    begin
      load "Data/shalour-powerup-windows-qa.rb"
      KalosShalourPowerUpWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/shalour-powerup-windows-error.txt", errors.join("\nCAUSE: "))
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
    protected=protected_inventory(game)
    tm98=stock_tm98_digest(game)
    original_gym=read(ROOT,f"scripts/regions/{gym.RUNTIME}")
    candidate=reward_retarget(original_gym)
    need(w.git_blob(read(ROOT,"scripts/regions/kalos_geosenge.py"))==
         "abd123301f887e58034251efe8562fba7e341e12" and
         w.git_blob(read(ROOT,f"scripts/regions/{geo.RUNTIME}"))==
         "6528a158b3c7c93ea28938c97da0d36f9d2b4eb4","Exact authored Geosenge source changed")
    need(w.git_blob(read(ROOT,"scripts/regions/kalos_reflection.py"))==
         "5e57b0f659fb9b280ccb7edc0fe5cf321a635f76" and
         w.git_blob(read(ROOT,f"scripts/regions/{ref.RUNTIME}"))==
         "bd8fe97c3f1d81bc6ed038aa08895576ec7f8982","Exact authored Reflection source changed")
    need(w.git_blob(read(ROOT,"scripts/regions/kalos_shalour_gym.py"))==
         "d8fc77de8386382bc68a1e772076f8843a93a642" and
         w.git_blob(read(ROOT,f"scripts/regions/{tower.RUNTIME}"))==
         "5430be59a9cec4beac3333098dcd2aebb9971319" and
         w.git_blob(read(ROOT,f"scripts/regions/{gym.RUNTIME}"))==
         "04f532e3384387650b7a729b2da66aed8824d847","Exact authored Tower or gym gate source changed")
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=source_tower.tower_palettes(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    updated=index.copy()
    max_order=max(v.attrs["@order"] for v in index.values())
    for addition,(symbol,idx) in enumerate(ids.items(),1):
        updated[idx]=ruby("RPG::MapInfo",name=f"QA Kalos {symbol}".encode("ascii"),parent_id=0,
                          order=max_order+addition,expanded=False,scroll_x=0,scroll_y=0)
    packed=serialize(updated)
    restored=loads(packed)
    need(set(restored)-set(index)==set(ids.values()) and all(restored[k]==v for k,v in index.items()),"Stock MapInfos damaged")
    fragments=leader_fragments(game)
    result.mkdir()
    (result/"protected.json").write_text(json.dumps(protected,sort_keys=True),encoding="ascii")
    (result/"stock-tm98.sha256").write_text(tm98,encoding="ascii")
    with (data/"shalour-powerup-claim-candidate.rb").open("xb") as f:
        f.write(candidate)
    with (data/"shalour-powerup-item-qa.rb").open("xb") as f:
        f.write(read(HERE,"powerup_item_qa.rb"))
    for file,body in fragments.items():
        with (game/file).open("xb") as dst:
            dst.write(body)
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
    with (data/"shalour-powerup-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_shalour_powerup.rb"))
    with (data/"shalour-powerup-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"shalour-powerup-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Shalour Power-Up QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    verify_protected(game,protected)
    print("KALOS_WINDOWS_SHALOUR_POWERUP_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
