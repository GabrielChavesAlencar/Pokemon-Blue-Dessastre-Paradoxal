"""Windows-only: Shalour promenade, Tower Council and authored rival."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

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
TOWN,PLAZA,HALL="SHALOUR","SHALOUR_CALCADA_TORRE","TORRE_MESTRA_TERREO"
SCOPE=(TOWN,PLAZA,HALL)
START=(1,18)
PROOF="KALOS_WINDOWS_SHALOUR_TOWER_NATIVE_OK:COUNCIL_RIVAL_WIN_GYM_GATE_ONLY_NO_MEGA"


def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def tower_palettes(source,old_tiles):
    full,graphics,packed=w.palettes(source,old_tiles)
    clone_table=loads(packed)
    roles=("5","7")
    need(clone_table[:len(old_tiles)]==old_tiles and
         tuple(full[role][0] for role in roles)==tuple(range(len(old_tiles),len(old_tiles)+2)),
         "Detached native tile palette clone indexes moved")
    tiles=clone_table[:len(old_tiles)+2]
    selected=set()
    for clone in tiles[-2:]:
        a=clone.attrs
        selected.add("Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png")
        selected.update("Graphics/Autotiles/"+w.text(x)+".png"
                        for x in a["@autotile_names"] if w.text(x))
    return {role:full[role] for role in roles},{k:graphics[k] for k in sorted(selected)},serialize(tiles)


def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==3,"Wrong detached town–Council scope")
    layouts=w.opening_layouts(shalour_tower_mode=True)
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
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        ref.bind(obj,area,dry,ports,w.SPRITE)
        if area==TOWN:
            gym.bind(obj,area,dry,ports,w.SPRITE)
        tower.bind(obj,area,dry,ports,w.SPRITE)
        actors[area]={k:(e.attrs["@x"],e.attrs["@y"]) for k,e in obj.attrs["@events"].items()}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={
        (TOWN,PLAZA):(4,(22,0),[12,19]),(PLAZA,TOWN):(1,(12,20),[22,1]),
        (PLAZA,HALL):(2,(12,6),[14,22]),(HALL,PLAZA):(1,(14,23),[12,7]),
    }
    need({k:(p["event"],p["trigger"],p["arrival"]) for k,p in links.items()}==expected and
         (actors[HALL][1601],actors[HALL][1602])==((14,8),(11,12)),
         "Authored promenade, Council transfers or rival changed")
    rows=[]
    area,at=TOWN,START
    def move(dest):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,dest,ground[area]))
        at=dest
    def portal(dest,p):
        nonlocal area,at
        move(tuple(p["standing"]))
        rows.append(("T",ids[area],*at,p["event"],w.dir_for(at,tuple(p["trigger"])),
                     ids[dest],*p["arrival"],p["arrival_direction"]))
        area,at=dest,tuple(p["arrival"])
    def act(event,standing,op):
        move(standing)
        face=w.dir_for(at,actors[area][event])
        rows.append((op,ids[area],*at,event,face))
    portal(PLAZA,links[TOWN,PLAZA])
    act(1601,(9,11),"P")
    portal(HALL,links[PLAZA,HALL])
    act(1601,(14,9),"G")
    act(1602,(11,13),"N")
    act(1602,(11,13),"F")
    act(1602,(11,13),"R")
    act(1603,(18,11),"K")
    portal(PLAZA,links[HALL,PLAZA])
    portal(TOWN,links[PLAZA,TOWN])
    move(START)
    need((area,at)==(TOWN,START),"Wrong native return")
    return maps,rows

HOOK=r"""    begin
      load "Data/shalour-tower-windows-qa.rb"
      KalosShalourTowerWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/shalour-tower-windows-error.txt", errors.join("\nCAUSE: "))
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
    need(w.git_blob(read(ROOT,"scripts/regions/kalos_shalour_tower.py"))==
         "3b125d26bec59a78126e8fa3a1b0982663732881" and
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
    sheets,graphics,tiles=tower_palettes(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    updated=index.copy()
    max_order=max(v.attrs["@order"] for v in index.values())
    for addition,(symbol,idx) in enumerate(ids.items(),1):
        updated[idx]=ruby("RPG::MapInfo",name=f"QA Kalos {symbol}".encode("ascii"),parent_id=0,
                          order=max_order+addition,expanded=False,scroll_x=0,scroll_y=0)
    packed=serialize(updated)
    restored=loads(packed)
    need(set(restored)-set(index)==set(ids.values()) and all(restored[k]==v for k,v in index.items()),"Stock MapInfos damaged")
    fragments=tower.fragments(game)
    result.mkdir()
    for filename in tower.PBS_NAMES:
        with (game/filename).open("xb") as f:
            f.write(fragments[filename])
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
    with (data/"shalour-tower-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_shalour_tower.rb"))
    with (data/"shalour-tower-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"shalour-tower-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Shalour Tower QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_SHALOUR_TOWER_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
