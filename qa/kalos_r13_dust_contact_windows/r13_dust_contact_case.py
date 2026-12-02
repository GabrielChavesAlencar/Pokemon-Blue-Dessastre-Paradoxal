from pathlib import Path
from collections import Counter
import os,re,sys,zlib
import standalone as w
import kalos_coumarine_coast as coast
import kalos_coumarine_rail as rail
import kalos_route13_fly as r13
import kalos_r13_dust as dust

HARNESS='qa/kalos_r13_dust_contact_windows/check_r13_dust_contact.rb'
HARNESS_BLOB="84bf7f7b3bb8695a8b4dfe0080c74157b023f490"
ROOT=w.ROOT
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb","KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb","KalosCyllage.rb","KalosCyllageField.rb","KalosGeosenge.rb","KalosReflection.rb","KalosRoute12Surf.rb",coast.RUNTIME,rail.RUNTIME,"KalosCoumarineGym.rb",r13.RUNTIME,"KalosPowerPlant.rb",dust.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
HILL,NORTH="COUMARINE_ALTA","R13_NORTE"
SCOPE=(HILL,NORTH)
START=(19,12)
PROOF="KALOS_WINDOWS_R13_DUST_CONTACT_NATIVE_OK:AUTHORED_MOUND_NATURAL_CHASE_ONE_LIVE_WILD_RUN_PHYSICAL_RETURN"
DIR={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}

def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))

def rail_palette(source,stock):
    sheets,graphics,packed=w.palettes(source,stock)
    clones=loads(packed)[:len(stock)+2]
    need(clones[:-2]==stock and [sheets[k][0] for k in ("5","7")]==[len(stock),len(stock)+1],"Original Windows palettes changed")
    used=set()
    for item in clones[-2:]:
        a=item.attrs
        used.add("Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png")
        used.update("Graphics/Autotiles/"+w.text(x)+".png" for x in a["@autotile_names"] if w.text(x))
    return {k:sheets[k] for k in ("5","7")},{k:graphics[k] for k in sorted(used)},serialize(clones)

def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong standalone Route 13 scope")
    layouts=w.opening_layouts(route13_fly_mode=True)
    maps,links,ground={},{},{}
    for area in SCOPE:
        spec=layouts[area]
        need(spec["kanto_map_role"]=="5","Authored Route 13 outdoor palette changed")
        obj,dry=w.native_map(spec,sheets["5"]); ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target)==r13.GATE:
                r13.gate(page)
            x,y=p["trigger"]; event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,
                  name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        npcs=rail.bind(obj,area,dry,ports,w.SPRITE)+r13.bind(obj,area,dry,ports,w.SPRITE,ids)
        if area==NORTH:
            need(dust.field_record(obj,area,dry,ports)["zones"]==dust.ZONES[NORTH],
                 "Author dust preflight drifted")
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(HILL,NORTH):(4,(18,23),(18,22),[13,1],2),(NORTH,HILL):(1,(13,0),(13,1),[18,22],8)}
    need({k:(p["event"],p["trigger"],p["standing"],p["arrival"],p["arrival_direction"])
          for k,p in links.items()}==expected,"Exact native Route 13 doors changed")
    zone=dust.cells(NORTH)
    need(len(zone)==39 and zone<=ground[NORTH],"Authored 39 northern dust coordinates no longer on dry ground")
    rows=[]; area,at=HILL,START
    def move(to):
        nonlocal at
        allowed=ground[area]-(zone if area==NORTH else set())
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,allowed)); at=to
    def portal(target):
        nonlocal area,at
        p=links[area,target]; move(p["standing"])
        d=DIR[tuple(b-a for a,b in zip(at,p["trigger"]))]
        rows.append(("T",ids[area],*at,p["event"],d,ids[target],*p["arrival"],p["arrival_direction"]))
        area,at=target,tuple(p["arrival"])
    portal(NORTH)
    move((12,9))
    for target in ((12,10),(11,10),(11,11),(12,11),(12,10)):
        need(target in ground[NORTH] and target in zone,"Exact original dust loop is not walkable")
        rows.append(("Z",ids[area],*at,DIR[tuple(b-a for a,b in zip(at,target))]))
        at=target
    # Live pursuit and exit are driven only by ordinary movement in Ruby.
    rows.append(("C",ids[area],*at,8))
    at=(12,9)
    portal(HILL)
    move(START)
    need(Counter(row[0] for row in rows)==dict(W=40,T=2,Z=5,C=1),"Exact isolated dust itinerary changed")
    return maps,rows


def north_binding(game,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong map-local binding scope")
    need(dust.ZONES[NORTH]==((8,10,12,12),(18,8,20,10),(18,15,22,17)) and
         dust.DIRT==((40,"DUGTRIO",26,28),(40,"TRAPINCH",26,28),(20,"GIBLE",26,28)),
         "Original northern dust data changed")
    need({row[1] for row in dust.DIRT}<=dust.catalogue(game,"pokemon"),"Exact stock dust species missing")
    zones=", ".join("["+", ".join(map(str,rect))+"].freeze" for rect in dust.ZONES[NORTH])
    species=", ".join(f"[{weight}, :{mon}, {lo}, {hi}].freeze" for weight,mon,lo,hi in dust.DIRT)
    return ("# Scoped Windows QA projection of original R13 dust; south is not mounted.\n"
            "module BlueKalosR13DustBindings\n"
            f"  ZONES = {{{ids[NORTH]} => [{zones}].freeze}}.freeze\n"
            f"  DIRTS = [{species}].freeze\nend\n").encode("ascii")


def native_harness():
    raw=read(ROOT,HARNESS)
    need(w.git_blob(raw)==HARNESS_BLOB,"Exact Windows native dust harness bytes changed")
    return raw


HOOK=r"""    begin
      load "Data/r13-dust-contact-windows-qa.rb"
      KalosR13DustContactWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/r13-dust-contact-windows-error.txt", errors.join("\nCAUSE: "))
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
    pins={
        "scripts/regions/KalosR13Dust.rb":"bedae89981f29baa1508e2a722adc7d320b0afb1",
        "scripts/regions/kalos_r13_dust.py":"caffc068972e522e0944817224a2805f7028c679",
        "scripts/regions/KalosPowerPlant.rb":"93745d168a2151be80bd05eef0472e3347268562",
        "scripts/regions/KalosRoute13Fly.rb":"7e1594223a8184b42c47876e8377c659637ed6c8",
        "scripts/regions/kalos_route13_fly.py":"fb7beca434c77277a279777929927aa3eac36f44",
        "scripts/regions/KalosCoumarineGym.rb":"7e0968e994300385ecd14100991614c20f2738c1",
        "scripts/regions/kalos_opening_bundle.py":"89d2fc3876e7343925d0f502676122ecf57e8ff7",
        "scripts/regions/kalos_coumarine_coast.py":"49c8304a12832ed93d0dd02d2f007099760bf566",
        "scripts/regions/kalos_coumarine_rail.py":"d08c5e3eb39fb038e09eebcaa3fe873c3eb46467",
        "scripts/regions/KalosCoumarineCoast.rb":"f66356e807f6e6ca1677ab350b8ef659f2125972",
        "scripts/regions/KalosCoumarineRail.rb":"40705c413a07dd6de3a713c80abc99cf27ca39ed",
    }
    for name,blob in pins.items():
        need(w.git_blob(read(ROOT,name))==blob,"Exact Coumarine source changed: "+name)
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=rail_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    bindings=north_binding(game,ids)
    harness=native_harness()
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
    with (data/"r13-dust-contact-windows-qa.rb").open("xb") as f:
        f.write(harness)
    with (data/dust.BINDINGS).open("xb") as f:
        f.write(bindings)
    with (data/"r13-dust-contact-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"r13-dust-contact-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Route13 North QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_R13_DUST_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
