from pathlib import Path
from collections import Counter
import os,re,sys,zlib
import standalone as w
import kalos_route_seven as bridge
import kalos_river_services as river

ROOT=w.ROOT
HARNESS="qa/kalos_r07_daycare_windows/check_r07_daycare.rb"
HARNESS_BLOB="a34b8af2f230acdd4fa835eade07186a3ffa1d83"
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb",bridge.RUNTIME,river.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
WEST,FIELD="R07_OESTE","CRECHE_R07"
SCOPE=(WEST,FIELD)
START=(35,11)
PROOF="KALOS_WINDOWS_R07_DAYCARE_NATIVE_OK:ORIGINAL_DOORS_REAL_DEPOSIT_TWO_STEP_EXP_DECLINE_PAID_SAME_POKEMON_RETURN"
DIR={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}

def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))

def city_palette(source,stock):
    sheets,graphics,packed=w.palettes(source,stock)
    clones=loads(packed)[:len(stock)+2]
    need(clones[:-2]==stock and (sheets["5"][0],sheets["7"][0])==(len(stock),len(stock)+1),"Original Windows palettes changed")
    used=set()
    for item in clones[-2:]:
        a=item.attrs
        used.add("Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png")
        used.update("Graphics/Autotiles/"+w.text(x)+".png" for x in a["@autotile_names"] if w.text(x))
    return {k:sheets[k] for k in ("5","7")},{k:graphics[k] for k in sorted(used)},serialize(clones)

def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong isolated Route 7 Day Care scope")
    layouts=w.opening_layouts(river_services=True)
    maps,links,ground={},{},{}
    for area in SCOPE:
        spec=layouts[area]
        role=spec["kanto_map_role"]
        need(role==("5" if area==WEST else "7"),"Authored Route 7 Day Care palette changed")
        obj,dry=w.native_map(spec,sheets[role]); ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            need((area,target) in ((WEST,FIELD),(FIELD,WEST)),"Expected original branch portals only")
            x,y=p["trigger"]; event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,
                  name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        npcs=bridge.bind_events(obj,area,dry,ports,w.SPRITE)+river.bind_events(obj,area,dry,ports,w.SPRITE)
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(WEST,FIELD):(4,(29,8),(29,9),[8,11],8),
              (FIELD,WEST):(1,(8,12),(8,11),[29,9],2)}
    need({k:(p["event"],p["trigger"],p["standing"],p["arrival"],p["arrival_direction"])
          for k,p in links.items()}==expected,"Exact native Route 7 Day Care doors changed")
    rows=[]; area,at=WEST,START
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area])); at=to
    def portal(op,target):
        nonlocal area,at
        p=links[area,target]; move(p["standing"])
        d=DIR[tuple(b-a for a,b in zip(at,p["trigger"]))]
        rows.append((op,ids[area],*at,p["event"],d,ids[target],*p["arrival"],p["arrival_direction"]))
        if op=="T":
            area,at=target,tuple(p["arrival"])
    portal("T",FIELD)
    move((8,5))
    for op in ("S","D"):
        rows.append((op,ids[area],*at,1200,8))
    move((8,6))
    move((8,5))
    for op in ("L","R"):
        rows.append((op,ids[area],*at,1200,8))
    portal("T",WEST)
    move(START)
    need(dict(Counter(row[0] for row in rows))==dict(W=30,T=2,S=1,D=1,L=1,R=1),"Exact authored Day Care route changed")
    return maps,rows

HOOK=r"""    begin
      load "Data/r07-daycare-windows-qa.rb"
      KalosR07DaycareWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/r07-daycare-windows-error.txt", errors.join("\nCAUSE: "))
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


def native_harness():
    source=read(ROOT,HARNESS)
    need(w.git_blob(source)==HARNESS_BLOB,"Exact native Route 7 Day Care harness changed: "+HARNESS)
    return source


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
    need(w.git_blob(read(game,"Data/items.dat"))=="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
         "Original Windows item catalogue changed")
    pins={
        "scripts/regions/KalosOpeningStory.rb":"c068b45564836a16d4d8245a804c90b5de80c44f",
        "scripts/regions/KalosPostViola.rb":"fe7eb9c263ed0870ee0e06e5c4ab940483c1644b",
        "scripts/regions/KalosCamphrier.rb":"85f1dedce1adfc6a88ee8a5b76690b84cd0c6907",
        "scripts/regions/KalosRouteSeven.rb":"03a65cfce8a913091378a3c788c3511bd7d92f04",
        "scripts/regions/kalos_route_seven.py":"f6c65ff63046113d2a8772646ccffa4274c5d848",
        "scripts/regions/KalosRiverServices.rb":"b799a84ca4ea5ee23b6b65030cd22d8c244a9c6c",
        "scripts/regions/kalos_river_services.py":"bcfc554f84df0237c5bc9636fc91116438455441",
        "scripts/regions/kalos_opening_terrain.py":"50830f04159b12a58598610dec85eef1b2c1ba14",
        "scripts/regions/kalos_opening_bundle.py":"89d2fc3876e7343925d0f502676122ecf57e8ff7",
    }
    for name,blob in pins.items():
        need(w.git_blob(read(ROOT,name))==blob,"Exact Route 7 Day Care source changed: "+name)
    harness=native_harness()
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=city_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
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
    with (data/"r07-daycare-windows-qa.rb").open("xb") as f:
        f.write(harness)
    with (data/"r07-daycare-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"r07-daycare-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Route 7 Day Care QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_R07_DAYCARE_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
