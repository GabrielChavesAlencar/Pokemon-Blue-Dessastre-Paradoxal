"""Native Windows Cyllage north gate and Route 10 south-to-Menhir route."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

import standalone as w
import kalos_cyllage as cyllage
import kalos_cyllage_field as field

HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
REGIONS_RUBY=w.REGIONS_RUBY
RUNTIME=(*w.RUNTIME,cyllage.RUNTIME,field.RUNTIME)
SLOT=w.SLOT
read=w.read
need=w.need
loads=w.loads
serialize=w.serialize
ruby=w.ruby
region_data=w.region_data
canonical_configs=w.canonical_configs
checked_stock=w.checked_stock
compiled_map_refs=w.compiled_map_refs
extract=w.extract
palettes=w.palettes
PROOF="KALOS_WINDOWS_R10_NATIVE_OK:HM04_CLIFF_NORTH_GATE_MENHIR_RETURN"
CITY="CYLLAGE"
ROAD="R10"
SCOPE=(CITY,ROAD)
START=(24,7)
BOULDER="Object boulder"
BOULDER_BLOB="276b12cb23c02f4e64ab9dbc5eb84702adfc8842"
WALLS={CITY:((30,8),6,(31,8)),ROAD:((17,3),8,(17,2))}


def outside_palette(source,old_tiles):
    full,graphics,packed=palettes(source,old_tiles)
    row=full["5"]
    need(row[0]==len(old_tiles),"Unexpected location of original outside palette clone")
    selected=loads(packed)[:len(old_tiles)+1]
    attrs=selected[-1].attrs
    pngs={"Graphics/Tilesets/"+w.text(attrs["@tileset_name"])+".png"}
    pngs.update("Graphics/Autotiles/"+w.text(name)+".png" for name in attrs["@autotile_names"] if w.text(name))
    need(selected[:-1]==old_tiles,"Stock palette not preserved")
    return {"5":row},{name:graphics[name] for name in sorted(pngs)},serialize(selected)


def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def geometry(source,sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong isolated two-map itinerary")
    layouts=w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,cyllage_mode=True,field_mode=True)
    maps,links,ground,actors,wall={},{},{},{},{}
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
            if (area,target)==field.GATE:
                field.apply_gate(page)
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=b"QA original R10 passage",pages=[page])
            links[area,target]=p
        records=cyllage.bind_events(obj,area,dry,ports,w.SPRITE)
        records+=field.bind_events(obj,area,dry,ports,w.SPRITE,BOULDER)
        actors[area]={r["event"]:tuple(r["tile"]) for r in records}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        standing,_,end=WALLS[area]
        need(standing in ground[area] and end not in dry,"Expected later exit has no wall")
        wall[area]=spec["local_tile_slots"][end[1]][end[0]][0]
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    n,s=links[CITY,ROAD],links[ROAD,CITY]
    need(set(links)=={(CITY,ROAD),(ROAD,CITY)} and
         (tuple(n["trigger"]),tuple(n["arrival"]),tuple(s["trigger"]),tuple(s["arrival"]))==
         ((17,0),(16,25),(16,26),(17,1)), "Wrong authored north-gate pair")
    try:
        w.walk((16,25),(25,12),ground[ROAD])
    except ValueError:
        pass
    else:
        raise ValueError("Strength annex accessible without moving the native boulder")
    rows=[]
    area,at=CITY,START
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area]))
        at=to
    def action(event,op,fixed=None):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in w.DIR.values():
            end=(x+dx,y+dy)
            if end in ground[area] and (fixed is None or fixed==end):
                try:
                    candidates.append((len(w.walk(at,end,ground[area])),end))
                except ValueError:
                    continue
        need(candidates,"Native authored action position unreachable")
        move(min(candidates)[1])
        rows.append((op,ids[area],*at,event,w.dir_for(at,(x,y))))
    def transfer(dest,p,op):
        nonlocal area,at
        move(tuple(p["standing"]))
        rows.append((op,ids[area],*at,p["event"],w.dir_for(at,tuple(p["trigger"])),ids[dest],*p["arrival"],p["arrival_direction"]))
        if op=="T":
            area,at=dest,tuple(p["arrival"])
    def blocked_wall(op):
        standing,d,_=WALLS[area]
        move(standing)
        rows.append((op,ids[area],*at,d,wall[area]))
    action(1001,"H")
    blocked_wall("B")
    transfer(ROAD,n,"D")
    transfer(ROAD,n,"T")
    action(1003,"S")
    action(1001,"P",(24,13))
    blocked_wall("B")
    transfer(CITY,s,"T")
    action(1001,"R")
    move(START)
    need((area,at)==(CITY,START),"Wrong R10 trial return")
    return maps,rows


HOOK=r"""    begin
      load "Data/r10-windows-qa.rb"
      KalosRouteTenWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/r10-windows-error.txt", errors.join("\nCAUSE: "))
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
    boulder=f"Graphics/Characters/{BOULDER}.png"
    raw=read(game,boulder)
    need(raw.startswith(bytes.fromhex("89504e470d0a1a0a")) and w.git_blob(raw)==BOULDER_BLOB,
         "Missing pinned native boulder sprite")
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=outside_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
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
    with (data/"r10-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_r10.rb"))
    with (data/"r10-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"r10-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Route 10 QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_R10_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
