"""Windows-only fixture walks the exact authored R10 pocket before/after push."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import zlib

import route_case as r
w=r.w
HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
REGIONS_RUBY=w.REGIONS_RUBY
RUNTIME=r.RUNTIME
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
outside_palette=r.outside_palette
aliases=r.aliases
PROOF="KALOS_WINDOWS_STRENGTH_NATIVE_OK:HM_LEARN_CLIFF_REAL_PUSH_TM73_ONCE"
CITY,ROAD=r.CITY,r.ROAD
START=r.START
BOULDER,BOULDER_BLOB=r.BOULDER,r.BOULDER_BLOB
ORIGIN=(24,12)
TARGET=(24,11)
STANDING=(24,13)
ANNEX=(25,12)


def geometry(source,sheets,ids):
    maps,_=r.geometry(source,sheets,ids) # identical bytes as prior native R10.
    specs=w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,
                             cyllage_mode=True,field_mode=True)
    links,ground,actors={},{},{}
    for area in (CITY,ROAD):
        _,dry=w.native_map(specs[area],sheets["5"])
        ports=w.ports_for(area,specs,dry)
        native=loads(maps[f"Map{ids[area]:03d}.rxdata"]).attrs["@events"]
        for port in ports:
            if port["target"] not in ids:
                continue
            event=native[port["event"]].attrs
            need((event["@x"],event["@y"])==tuple(port["trigger"]),"Authored R10 portal drift")
            links[area,port["target"]]=port
        actors[area]={num:(ev.attrs["@x"],ev.attrs["@y"]) for num,ev in native.items() if num>=1000}
        # Also exclude other native NPCs (e.g. Cyllage guide event 901).
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{(e.attrs["@x"],e.attrs["@y"]) for e in native.values()}
    need(len(maps)==2 and actors[ROAD][1001]==ORIGIN and TARGET in ground[ROAD] and
         ORIGIN not in ground[ROAD] and STANDING in ground[ROAD],"Original boulder/path changed")
    try:
        w.walk(STANDING,ANNEX,ground[ROAD])
    except ValueError:
        pass
    else:
        raise ValueError("The real boulder no longer isolates the R10 annex")

    rows=[]
    area,at=CITY,START
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area]))
        at=to
    def acts(event,sequence,fixed=None):
        x,y=actors[area][event]
        options=[]
        for dx,dy in w.DIR.values():
            pos=(x+dx,y+dy)
            if pos in ground[area] and (fixed is None or pos==fixed):
                try:
                    options.append((len(w.walk(at,pos,ground[area])),pos))
                except ValueError:
                    pass
        need(options,"Native pocket NPC unreachable")
        move(min(options)[1])
        rows.extend((op,ids[area],*at,event,w.dir_for(at,(x,y))) for op in sequence)
    def transfer(dest):
        nonlocal area,at
        gate=links[area,dest]
        move(tuple(gate["standing"]))
        rows.append(("T",ids[area],*at,gate["event"],w.dir_for(at,tuple(gate["trigger"])),
                     ids[dest],*gate["arrival"],gate["arrival_direction"]))
        area,at=dest,tuple(gate["arrival"])
    acts(1001,"H")
    transfer(ROAD)
    acts(1001,"BLNP",STANDING)
    # The outline changes only after the engine has actually moved event 1001.
    ground[ROAD]=(ground[ROAD]|{ORIGIN})-{TARGET}
    move(ANNEX)
    acts(1002,"GX")
    transfer(CITY)
    move(START)
    need((area,at)==(CITY,START) and maps==r.geometry(source,sheets,ids)[0],"Wrong return or changed map bytes")
    return maps,rows


HOOK=r"""    begin
      load "Data/strength-windows-qa.rb"
      KalosStrengthWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/strength-windows-error.txt", errors.join("\nCAUSE: "))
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
    with (data/"strength-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_strength.rb"))
    with (data/"strength-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"strength-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Strength QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_STRENGTH_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
