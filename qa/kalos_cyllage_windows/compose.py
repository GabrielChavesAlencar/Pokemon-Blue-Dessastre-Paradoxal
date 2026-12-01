"""Standalone Windows egress trial: actual Ambrette Aquarium/R08/Cyllage.

Only authored terrain/events and original Windows reports are exercised.
"""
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
HEX=w.HEX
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
PROOF="KALOS_WINDOWS_CYLLAGE_NATIVE_OK:AQUARIUM_R08_SOUTH_GATE_CENTER_GYM_RETURN"
TOWN="AMBRETTE"
AQUARIUM="AQUARIO_AMBRETTE"
COAST="R08_BAIXA"
CITY="CYLLAGE"
CENTER="CENTRO_CYLLAGE"
GYM="GINASIO_CYLLAGE"
START=(18,8) # Previous native proof's laboratory door arrival.
TRANSFERS=(AQUARIUM,COAST,CITY,CENTER,CITY,GYM,CITY,COAST,AQUARIUM,TOWN)
EDGES={edge for a,b in ((TOWN,AQUARIUM),(AQUARIUM,COAST),(COAST,CITY),(CITY,CENTER),(CITY,GYM))
       for edge in ((a,b),(b,a))}
SCOPE=tuple(sorted((TOWN,AQUARIUM,COAST,CITY,CENTER,GYM,"CENTRO")))
# Never create an authored destination for either future passage.
WALLS={(17,1):(8,(17,0)),(30,8):(6,(31,8))}


def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))


def geometry(source,sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==len(SCOPE),"Wrong seven quarantined map aliases")
    layouts=w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,cyllage_mode=True)
    stock_tiles=loads(read(source,"Data/Tilesets.rxdata"))
    maps,links,ground,actors,wall_tiles={},{},{},{},{}
    for area in SCOPE:
        spec=layouts[area]
        if area==GYM:
            spec=w.connection.adapt_cave(source,{"36":36},stock_tiles,spec,read)
            need(set(v for row in spec["local_tile_slots"] for v in row)=={(610,0),(513,0)},"Wrong native gym palette")
        obj,dry=w.native_map(spec,sheets[spec["kanto_map_role"]])
        portals=w.ports_for(area,layouts,dry)
        for p in portals:
            target=p["target"]
            if (area,target) not in EDGES:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target)==cyllage.GATE:
                cyllage.apply_gate(page)
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=b"QA original passage",pages=[page])
            links[area,target]=p
        records=w.ambrette.bind_events(obj,area,dry,portals,w.SPRITE)
        records+=w.glittering.bind_events(obj,area,dry,portals,w.SPRITE)
        records+=cyllage.bind_events(obj,area,dry,portals,w.SPRITE)
        actors[area]={r["event"]:tuple(r["tile"]) for r in records}
        ground[area]=dry-{tuple(p["trigger"]) for p in portals}-set(actors[area].values())
        if area==CITY:
            need({p["target"] for p in portals}=={COAST,CENTER,GYM},"Surprise future Cyllage portal")
            for standing,(_,end) in WALLS.items():
                need(standing in ground[area] and end not in dry,"Future Cyllage frontier not physically sealed")
                wall_tiles[standing]=spec["local_tile_slots"][end[1]][end[0]][0]
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    need(set(links)==EDGES and len(maps)==7 and tuple(links[COAST,CITY]["trigger"])==(10,0) and
         tuple(links[COAST,CITY]["arrival"])==(16,25),"Wrong authored north-coast/south-city connection")
    area,at=TOWN,START
    rows=[]
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area]))
        at=to
    def action(event,seq):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in w.DIR.values():
            end=(x+dx,y+dy)
            if end in ground[area]:
                try:
                    candidates.append((len(w.walk(at,end,ground[area])),end))
                except ValueError:
                    continue
        need(candidates,"Authored Cyllage NPC unreachable")
        move(min(candidates)[1])
        rows.extend((op,ids[area],*at,event,w.dir_for(at,(x,y))) for op in seq)
    def transfer(dest,label):
        p=links[area,dest]
        move(tuple(p["standing"]))
        rows.append((label,ids[area],*at,p["event"],w.dir_for(at,tuple(p["trigger"])),ids[dest],*p["arrival"],p["arrival_direction"]))
        return tuple(p["arrival"])
    for i,dest in enumerate(TRANSFERS):
        if i==2:
            action(701,"P")
            transfer(dest,"D")
            action(701,"S")
        if i==3:
            action(901,"G")
            for standing,(direction,_) in WALLS.items():
                move(standing)
                rows.append(("B",ids[area],*at,direction,wall_tiles[standing]))
        if i==4:
            action(901,"NH")
        if i==6:
            action(905,"K")
        at=transfer(dest,"T")
        area=dest
    counts=dict(Counter(row[0] for row in rows))
    need({k:v for k,v in counts.items() if k!="W"}=={
        "T":10,"P":1,"D":1,"S":1,"G":1,"B":2,"N":1,"H":1,"K":1
    } and (area,at)==(TOWN,(9,8)),"Wrong isolated walking itinerary")
    return maps,rows


HOOK=r"""    begin
      load "Data/cyllage-windows-qa.rb"
      KalosCyllageWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/cyllage-windows-error.txt", errors.join("\nCAUSE: "))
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
    with (data/"cyllage-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_cyllage.rb"))
    with (data/"cyllage-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"cyllage-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Cyllage QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_CYLLAGE_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
