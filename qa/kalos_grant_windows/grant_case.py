"""Independent stock Windows test for genuine Grant and the regional badge."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

import standalone as w
import kalos_cyllage as cyllage

HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
REGIONS_RUBY=w.REGIONS_RUBY
RUNTIME=(*w.RUNTIME,cyllage.RUNTIME)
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
PROOF="KALOS_WINDOWS_GRANT_NATIVE_OK:AMAURA_TYRUNT_CLIFF_ONCE_NATIVE_ROCKTOMB"
CITY="CYLLAGE"
GYM="GINASIO_CYLLAGE"
SCOPE=(CITY,GYM)
START=(24,7) # previous native route's authored building door.
TRANSFERS=(GYM,CITY)



def gym_palettes(source,old_tiles):
    entries,graphics,packed=palettes(source,old_tiles)
    complete=loads(packed)
    selected={}
    used=set()
    new=old_tiles.copy()
    for role in ("5","36"):
        old_slot,*details=entries[role]
        tile=complete[old_slot]
        attrs=tile.attrs
        made=len(new)
        attrs["@id"]=made
        new.append(tile)
        selected[role]=(made,*details)
        sheet=w.text(attrs["@tileset_name"])
        used.add(f"Graphics/Tilesets/{sheet}.png")
        used.update(f"Graphics/Autotiles/{a}.png" for d in attrs["@autotile_names"] if (a:=w.text(d)))
    need(new[:len(old_tiles)]==old_tiles and len(new)==len(old_tiles)+2,"Stock palette layout changed")
    return selected,{name:graphics[name] for name in sorted(used)},serialize(new)


def grant_fragments(game):
    original=cyllage.source_fragments(game)
    headers=(b"[BLUE_KALOS_GRANT]",b"[BLUE_KALOS_GRANT,Grant,0]")
    selected={}
    for name,wanted in zip(cyllage.PBS_NAMES,headers,strict=True):
        blocks=re.split(rb"(?m)(?=^\[)",original[name])
        exact=[b for b in blocks if b.splitlines() and b.splitlines()[0]==wanted]
        need(len(exact)==1,"Duplicate or missing authored Grant entry")
        selected[name]=exact[0]
    return selected

def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def geometry(source,sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong isolated Gym maps")
    layouts=w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,cyllage_mode=True)
    stock_tiles=loads(read(source,"Data/Tilesets.rxdata"))
    maps,links,ground,actors={},{},{},{}
    for area in SCOPE:
        spec=layouts[area]
        if area==GYM:
            spec=w.connection.adapt_cave(source,{"36":36},stock_tiles,spec,read)
            need(set(v for row in spec["local_tile_slots"] for v in row)=={(610,0),(513,0)},"Wrong native gym palette")
        obj,dry=w.native_map(spec,sheets[spec["kanto_map_role"]])
        portals=w.ports_for(area,layouts,dry)
        for p in portals:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=b"QA original Gym passage",pages=[page])
            links[area,target]=p
        npcs=cyllage.bind_events(obj,area,dry,portals,w.SPRITE)
        actors[area]={r["event"]:tuple(r["tile"]) for r in npcs}
        ground[area]=dry-{tuple(p["trigger"]) for p in portals}-set(actors[area].values())
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    enter,leave=links[CITY,GYM],links[GYM,CITY]
    need((tuple(enter["trigger"]),tuple(enter["arrival"]),tuple(leave["trigger"]),tuple(leave["arrival"]))==
         ((24,6),(12,21),(12,22),START) and set(links)=={(CITY,GYM),(GYM,CITY)} and
         actors[GYM][905]==(12,3),"Native Cyllage Gym event or passage changed")
    it=[]
    area,at=CITY,START
    def move(to):
        nonlocal at
        it.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area]))
        at=to
    def transfer(dest,g):
        nonlocal area,at
        move(tuple(g["standing"]))
        it.append(("T",ids[area],*at,g["event"],w.dir_for(at,tuple(g["trigger"])),ids[dest],*g["arrival"],g["arrival_direction"]))
        area,at=dest,tuple(g["arrival"])
    transfer(GYM,enter)
    x,y=actors[GYM][905]
    alternatives=[]
    for dx,dy in w.DIR.values():
        end=(x+dx,y+dy)
        if end in ground[GYM]:
            try:
                alternatives.append((len(w.walk(at,end,ground[GYM])),end))
            except ValueError:
                pass
    need(alternatives,"Grant inaccessible")
    move(min(alternatives)[1])
    it.extend((op,ids[GYM],*at,905,w.dir_for(at,(x,y))) for op in "NFR")
    transfer(CITY,leave)
    need((area,at)==(CITY,START),"Wrong Grant phase return")
    return maps,it


HOOK=r"""    begin
      load "Data/grant-windows-qa.rb"
      KalosGrantWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/grant-windows-error.txt", errors.join("\nCAUSE: "))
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
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=gym_palettes(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(source,sheets,ids)
    updated=index.copy()
    max_order=max(v.attrs["@order"] for v in index.values())
    for addition,(symbol,idx) in enumerate(ids.items(),1):
        updated[idx]=ruby("RPG::MapInfo",name=f"QA Kalos {symbol}".encode("ascii"),parent_id=0,
                          order=max_order+addition,expanded=False,scroll_x=0,scroll_y=0)
    packed=serialize(updated)
    restored=loads(packed)
    need(set(restored)-set(index)==set(ids.values()) and all(restored[k]==v for k,v in index.items()),"Stock MapInfos damaged")
    fragments=grant_fragments(game)
    for name in cyllage.PBS_NAMES:
        need(name in fragments and isinstance(fragments[name],bytes),"Missing exact authored Grant PBS")
    result.mkdir()
    for name in cyllage.PBS_NAMES:
        with (game/name).open("xb") as f:
            f.write(fragments[name])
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
    with (data/"grant-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_grant.rb"))
    with (data/"grant-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"grant-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Grant QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_GRANT_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
