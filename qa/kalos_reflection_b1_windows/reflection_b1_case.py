"""Windows-only native Echo Gallery stairs, Tierno and first-subfloor junction."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

import route_case as r
import kalos_geosenge as geo
import kalos_reflection as ref

w=r.w
HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
RUNTIME=(*r.RUNTIME,geo.RUNTIME,ref.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
GALLERY,B1="REFLEXOS_ENTRADA","REFLEXOS_B1"
SCOPE=(GALLERY,B1)
START=(13,12)
JUNCTION=(17,9)
PROOF="KALOS_WINDOWS_REFLECTION_B1_NATIVE_OK:ECHO_STAIRS_TIERNO_TM70_ONCE_JUNCTION_RETURN"


def aliases(index,files,reserved):
    pair=r.aliases(index,files,reserved)
    return dict(zip(SCOPE,pair.values(),strict=True))


def cave_palette(source,old_tiles):
    full,graphics,packed=w.palettes(source,old_tiles)
    before=loads(packed)
    old_slot,*rest=full["36"]
    need(before[:len(old_tiles)]==old_tiles and old_slot>=len(old_tiles),
         "Original archive cave palette clone drift")
    clone=before[old_slot]
    a=clone.attrs
    a["@id"]=len(old_tiles)
    selected={"Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png"}
    selected.update("Graphics/Autotiles/"+w.text(x)+".png"
                    for x in a["@autotile_names"] if w.text(x))
    return {"36":(len(old_tiles),*rest)}, {k:graphics[k] for k in sorted(selected)}, serialize(old_tiles+[clone])


def geometry(source,sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong detached Echo Gallery–B1 scope")
    layouts=w.opening_layouts(reflection_mode=True)
    stock_tiles=loads(read(source,"Data/Tilesets.rxdata"))
    maps,links,ground,actors={},{},{},{}
    for area in SCOPE:
        spec=w.connection.adapt_cave(source,{"36":36},stock_tiles,layouts[area],read)
        need(set(v for row in spec["local_tile_slots"] for v in row)=={(610,0),(513,0)},"Reflections palette drift")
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
        actors[area]={k:(e.attrs["@x"],e.attrs["@y"]) for k,e in obj.attrs["@events"].items()}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    down,up=links[GALLERY,B1],links[B1,GALLERY]
    need(set(links)=={(GALLERY,B1),(B1,GALLERY)} and
         (down["trigger"],down["arrival"],up["trigger"],up["arrival"])==
         ((24,2),[4,21],(4,22),[24,3]) and
         (actors[B1][1401],actors[B1][1404])==((14,15),(16,9)),
         "Original Echo stairs, Tierno or guide changed")
    rows=[]
    area,at=GALLERY,START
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
    def actions(event,standing,*ops):
        move(standing)
        face=w.dir_for(at,actors[area][event])
        rows.extend((op,ids[area],*at,event,face) for op in ops)
    portal(B1,down)
    actions(1401,(14,16),"N","F","R")
    move(JUNCTION)
    rows.append(("J",ids[B1],*JUNCTION))
    actions(1404,JUNCTION,"G")
    portal(GALLERY,up)
    move(START)
    need((area,at)==(GALLERY,START),"Wrong native return")
    return maps,rows

HOOK=r"""    begin
      load "Data/reflection-b1-windows-qa.rb"
      KalosReflectionB1WindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/reflection-b1-windows-error.txt", errors.join("\nCAUSE: "))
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
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=cave_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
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
    with (data/"reflection-b1-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_reflection_b1.rb"))
    with (data/"reflection-b1-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"reflection-b1-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Reflection B1 QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_REFLECTION_B1_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
