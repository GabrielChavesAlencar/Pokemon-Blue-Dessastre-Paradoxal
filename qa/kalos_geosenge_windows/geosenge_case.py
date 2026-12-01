"""Standalone Windows native Flare gate and R10–Geosenge itinerary."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

import route_case as r
import kalos_geosenge as geo

w=r.w
HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
RUNTIME=(*r.RUNTIME,geo.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
ROAD,TOWN="R10","GEOSENGE"
SCOPE=(ROAD,TOWN)
START=(16,25)
PROOF="KALOS_WINDOWS_GEOSENGE_NATIVE_OK:THREE_FLARE_WINS_GATE_DENIES_TWO_NATIVE_ROUNDTRIP"


def aliases(index,files,reserved):
    pair=r.aliases(index,files,reserved)
    return dict(zip(SCOPE,pair.values(),strict=True))


def flare_fragments(base):
    # Same typed trainer rows as geo.fragments, without generating an
    # encounter file or naming an ID for the unmounted R11.
    types = {k:v for k,v in geo.TYPES.items() if k.startswith("BLUE_KALOS_R10_FLARE_")}
    roster = [row for row in geo.TRAINERS if row[0] in types]
    need(tuple(types)==("BLUE_KALOS_R10_FLARE_M","BLUE_KALOS_R10_FLARE_F") and
         tuple((k,n,v) for k,n,v,_ in roster)==((tuple(types)[0],"Recruta",1),
             (tuple(types)[1],"Recruta",2),(tuple(types)[1],"Recruta",3)),
         "Missing, duplicate, or reordered authored Flare source")
    need(not set(types)&geo.catalogue(base,"trainer_types"),"Authored Flare IDs already registered")
    need({species for _,_,_,party in roster for species,_,_ in party}<=geo.catalogue(base,"pokemon"),
         "Stock Windows species required by same source Flare roster missing")
    t,teams=[],[]
    for key,(name,gender,money) in types.items():
        t.extend((f"[{key}]",f"Name = {name}",f"Gender = {gender}",f"BaseMoney = {money}",""))
    for kind,name,version,party in roster:
        teams.extend((f"[{kind},{name},{version}]","LoseText = Boa batalha!"))
        for species,level,gender in party:
            teams.extend((f"Pokemon = {species},{level}",f"    Gender = {gender}"))
        teams.append("")
    return {key:("\n".join(rows)+"\n").encode() for key,rows in zip(geo.PBS_NAMES[:2],(t,teams),strict=True)}


def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong detached R10–Geosenge scope")
    layouts=w.opening_layouts(geosenge=True)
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
            if (area,target)==(ROAD,TOWN):
                geo.gate(page,"geo")
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,name=b"QA native Menhir passage",pages=[page])
            links[area,target]=p
        if area==ROAD:
            r.field.bind_events(obj,area,dry,ports,w.SPRITE,r.BOULDER)
        actors[area]={rec["event"]:tuple(rec["tile"]) for rec in geo.bind(obj,area,dry,ports,w.SPRITE)}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{
            (e.attrs["@x"],e.attrs["@y"]) for e in obj.attrs["@events"].values()}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    north,south=links[ROAD,TOWN],links[TOWN,ROAD]
    need(set(links)=={(ROAD,TOWN),(TOWN,ROAD)} and
         (north["event"],north["trigger"],north["arrival"],south["trigger"],south["arrival"])==
         (2,(17,0),[15,21],(15,22),[17,1]),"Original north/south Menhir gate changed")
    rows=[]
    area,at=ROAD,START
    def move(dest):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,dest,ground[area]))
        at=dest
    def act(event,*ops):
        x,y=actors[area][event]
        alternates=[]
        for dx,dy in w.DIR.values():
            to=(x+dx,y+dy)
            if to in ground[area]:
                try:
                    alternates.append((len(w.walk(at,to,ground[area])),to))
                except ValueError:
                    continue
        need(alternates,"Authored NPC walk unreachable")
        move(min(alternates)[1])
        rows.extend((op,ids[area],*at,event,w.dir_for(at,(x,y))) for op in ops)
    def portal(dest,p,op):
        nonlocal area,at
        move(tuple(p["standing"]))
        rows.append((op,ids[area],*at,p["event"],w.dir_for(at,tuple(p["trigger"])),
                     ids[dest],*p["arrival"],p["arrival_direction"]))
        if op=="T":
            area,at=dest,tuple(p["arrival"])
    act(1301,"N","F")
    act(1302,"F")
    portal(TOWN,north,"D")
    act(1303,"F","R")
    portal(TOWN,north,"T")
    act(1301,"S")
    portal(ROAD,south,"T")
    move(START)
    need((area,at)==(ROAD,START),"Wrong native return")
    return maps,rows

HOOK=r"""    begin
      load "Data/geosenge-windows-qa.rb"
      KalosGeosengeWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/geosenge-windows-error.txt", errors.join("\nCAUSE: "))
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
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=r.outside_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(source,sheets,ids)
    updated=index.copy()
    max_order=max(v.attrs["@order"] for v in index.values())
    for addition,(symbol,idx) in enumerate(ids.items(),1):
        updated[idx]=ruby("RPG::MapInfo",name=f"QA Kalos {symbol}".encode("ascii"),parent_id=0,
                          order=max_order+addition,expanded=False,scroll_x=0,scroll_y=0)
    packed=serialize(updated)
    restored=loads(packed)
    need(set(restored)-set(index)==set(ids.values()) and all(restored[k]==v for k,v in index.items()),"Stock MapInfos damaged")
    fragments=flare_fragments(game)
    boulder=read(game,f"Graphics/Characters/{r.BOULDER}.png")
    need(w.git_blob(boulder)==r.BOULDER_BLOB,"Original native boulder changed")
    result.mkdir()
    for name in geo.PBS_NAMES[:2]:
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
    with (data/"geosenge-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_geosenge.rb"))
    with (data/"geosenge-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"geosenge-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Geosenge QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_GEOSENGE_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
