from pathlib import Path
from collections import Counter
import os,re,sys,zlib
import standalone as w
import kalos_coumarine_coast as coast
import kalos_coumarine_rail as rail
import kalos_route13_fly as r13
import kalos_power_plant as power
import kalos_power_generator as gen
import kalos_lumiose_north as north
import kalos_prism_tower as tower

ROOT=w.ROOT
HARNESS="qa/kalos_prism_clemont_windows/check_prism_clemont.rb"
HARNESS_BLOB="229560be677f43f9ddb9bdd4f8533b7204accf5c"
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb","KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb","KalosCyllage.rb","KalosCyllageField.rb","KalosGeosenge.rb","KalosReflection.rb","KalosRoute12Surf.rb",coast.RUNTIME,rail.RUNTIME,"KalosCoumarineGym.rb",r13.RUNTIME,power.RUNTIME,gen.RUNTIME,north.RUNTIME,tower.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
QUIZ,ARENA="TORRE_PRISMA_QUIZ","TORRE_PRISMA_ARENA"
SCOPE=(QUIZ,ARENA)
START=(14,23)
PROOF="KALOS_WINDOWS_PRISM_CLEMONT_NATIVE_OK:THREE_NATIVE_KOS_VOLTAGE_TM24_5920_ONCE_REENTRY_RETURN"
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
    need(clones[:-2]==stock and [sheets[k][0] for k in ("5","7")]==[len(stock),len(stock)+1],"Original Windows palettes changed")
    used=set()
    for item in clones[-2:]:
        a=item.attrs
        used.add("Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png")
        used.update("Graphics/Autotiles/"+w.text(x)+".png" for x in a["@autotile_names"] if w.text(x))
    return {k:sheets[k] for k in ("5","7")},{k:graphics[k] for k in sorted(used)},serialize(clones)

def geometry(sheets,ids):
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==2,"Wrong isolated Prism Clemont scope")
    layouts=w.opening_layouts(prism_tower_mode=True)
    maps,links,ground={},{},{}
    for area in SCOPE:
        spec=layouts[area]
        role=spec["kanto_map_role"]
        need(role=="7","Authored Prism Clemont palette changed")
        obj,dry=w.native_map(spec,sheets[role]); ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target) in tower.GATES:
                tower.gate(page,tower.GATES[area,target][0])
            x,y=p["trigger"]; event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,
                  name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        npcs=north.bind(obj,area,dry,ports,w.SPRITE)+tower.bind(obj,area,dry,ports,w.SPRITE)
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(QUIZ,ARENA):(2,(15,2),(15,3),[10,15],8),(ARENA,QUIZ):(1,(10,16),(10,15),[15,3],2)}
    need({k:(p["event"],p["trigger"],p["standing"],p["arrival"],p["arrival_direction"])
          for k,p in links.items()}==expected,"Exact native Prism doors changed")
    rows=[]; area,at=QUIZ,START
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
    portal("T",ARENA)
    move((10,5))
    rows.append(("F",ids[area],*at,2901,8))
    portal("T",QUIZ)
    portal("T",ARENA)
    move((10,5))
    rows.append(("R",ids[area],*at,2901,8))
    portal("T",QUIZ)
    move(START)
    return maps,rows

def clemont_pbs(game):
    original=tower.fragments(game)
    trainer_type, trainer="BLUE_KALOS_PRISM_LEADER","Clemont"
    need(tower.CLEMONT==(
        ("EMOLGA",35,"male","STATIC","VOLTSWITCH,QUICKATTACK,AERIALACE"),
        ("MAGNETON",35,None,"STURDY","THUNDERBOLT,ELECTRICTERRAIN,MIRRORSHOT"),
        ("HELIOLISK",37,"male","DRYSKIN","THUNDERBOLT,QUICKATTACK,GRASSKNOT")),
        "Exact authored Clemont data changed")
    def scoped(raw,key):
        body=raw.decode("utf-8")
        headers=list(re.finditer(r"(?m)^\[([^\r\n\]]+)\][ \t]*$",body))
        found=[body[m.start():headers[i+1].start() if i+1<len(headers) else len(body)]
               for i,m in enumerate(headers) if m[1]==key]
        need(len(found)==1,"Exact Clemont PBS section missing or duplicate: "+key)
        return found[0].encode()
    types,trainers=tower.PBS_NAMES
    return {types:scoped(original[types],trainer_type),
            trainers:scoped(original[trainers],f"{trainer_type},{trainer},0")}


HOOK=r"""    begin
      load "Data/prism-clemont-windows-qa.rb"
      KalosPrismClemontWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/prism-clemont-windows-error.txt", errors.join("\nCAUSE: "))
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
    need(w.git_blob(source)==HARNESS_BLOB,"Exact native Prism Clemont harness changed: "+HARNESS)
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
    pins={
        "scripts/regions/KalosPrismTower.rb":"4320ded207e0adbebd9f2a65b5df7be6047c34ce",
        "scripts/regions/kalos_prism_tower.py":"fb9ef700e8c494b058972bc85eab38cad8ee3c49",
        "scripts/regions/KalosLumioseNorth.rb":"5bfecbc4b89c4d01d27d5caefb7c6cd630fbf79b",
        "scripts/regions/kalos_lumiose_north.py":"7c8be5cb4518a71483ddd8e5f21993884672f2b7",
        "scripts/regions/KalosPowerGenerator.rb":"5932beb5636c71bcc9cf2fec5a9fd2dba9f913d0",
        "scripts/regions/kalos_power_generator.py":"4bf42dc7c1fddd3136d99d50d1d051cdd665310b",
        "scripts/regions/KalosPowerPlant.rb":"93745d168a2151be80bd05eef0472e3347268562",
        "scripts/regions/kalos_power_plant.py":"621fa4a74e3afd2f3b204a08953af8a87d3b3daf",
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
        need(w.git_blob(read(ROOT,name))==blob,"Exact Prism Clemont source changed: "+name)
    harness=native_harness()
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=city_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    pbs=clemont_pbs(game)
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
    for filename,body in pbs.items():
        with (game/filename).open("xb") as f:
            f.write(body)
    for filename in RUNTIME:
        with (data/filename).open("xb") as f:
            f.write(read(ROOT,f"scripts/regions/{filename}"))
    for filename,source in (("RegionsData.rb",region_data(ROOT)),("Regions.rb",read(ROOT,REGIONS_RUBY))):
        with (data/filename).open("xb") as f:
            f.write(source)
    with (data/"prism-clemont-windows-qa.rb").open("xb") as f:
        f.write(harness)
    with (data/"prism-clemont-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"prism-clemont-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Prism Clemont QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_PRISM_CLEMONT_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
