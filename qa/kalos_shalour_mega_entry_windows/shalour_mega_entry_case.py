"""Native Tower upper stairs, three real source guards and terrace approach."""
from collections import Counter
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
import kalos_tower_mega as mega
import kalos_shalour_tower as tower

w=r.w
HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
RUNTIME=(*r.RUNTIME,geo.RUNTIME,ref.RUNTIME,gym.RUNTIME,tower.RUNTIME,mega.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
GROUND,UPPER,TERRACE="TORRE_MESTRA_TERREO","TORRE_MESTRA_SUPERIOR","TORRE_MESTRA_TERRACO"
SCOPE=(GROUND,UPPER,TERRACE)
START=(14,22)
PROOF="KALOS_WINDOWS_SHALOUR_MEGA_ENTRY_NATIVE_OK:THREE_GUARDS_FOUR_TRANSFERS_TERRACE_APPROACH_NO_MEGA"


def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==3,"Wrong detached Tower upper scope")
    layouts=w.opening_layouts(tower_mega_mode=True)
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
            if (area,target)==mega.GATE:
                mega.gate(page)
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        ref.bind(obj,area,dry,ports,w.SPRITE)
        tower.bind(obj,area,dry,ports,w.SPRITE)
        mega.bind(obj,area,dry,ports,w.SPRITE)
        actors[area]={k:(e.attrs["@x"],e.attrs["@y"]) for k,e in obj.attrs["@events"].items()}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={
        (GROUND,UPPER):(2,(24,4),[6,18]),(UPPER,GROUND):(2,(6,19),[24,5]),
        (UPPER,TERRACE):(1,(8,1),[12,15]),(TERRACE,UPPER):(1,(12,16),[8,2]),
    }
    need({k:(p["event"],p["trigger"],p["arrival"]) for k,p in links.items()}==expected and
         actors[TERRACE][1801]==(12,5),"Authored tower stair or terrace challenger changed")
    rows=[]
    area,at=GROUND,START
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
    for op in ("D","B","R"):
        portal(UPPER,links[GROUND,UPPER],op)
    portal(UPPER,links[GROUND,UPPER])
    portal(TERRACE,links[UPPER,TERRACE])
    move((12,6))
    rows.append(("A",ids[TERRACE],12,6,1801,8))
    portal(UPPER,links[TERRACE,UPPER])
    portal(GROUND,links[UPPER,GROUND])
    move(START)
    need((area,at)==(GROUND,START),"Wrong native return")
    return maps,rows

HOOK=r"""    begin
      load "Data/shalour-mega-entry-windows-qa.rb"
      KalosShalourMegaEntryWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/shalour-mega-entry-windows-error.txt", errors.join("\nCAUSE: "))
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
    need(w.git_blob(read(ROOT,"scripts/regions/kalos_tower_mega.py"))==
         "2a0064270502a326817a7b98d0902bd479f332a2" and
         w.git_blob(read(ROOT,f"scripts/regions/{mega.RUNTIME}"))==
         "da146c52eacea8c9333359ba173747981c3e806b","Exact authored Tower upper source changed")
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
    with (data/"shalour-mega-entry-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_shalour_mega_entry.rb"))
    with (data/"shalour-mega-entry-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"shalour-mega-entry-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Shalour Tower Upper Entry QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_SHALOUR_MEGA_ENTRY_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
