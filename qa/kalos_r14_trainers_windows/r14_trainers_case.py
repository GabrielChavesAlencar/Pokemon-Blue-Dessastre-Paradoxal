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
import kalos_route12_surf as surf
import kalos_laverre_trail as trail

ROOT=w.ROOT
HARNESS="qa/kalos_r14_trainers_windows/check_r14_trainers.rb"
HARNESS_BLOB="79133663ac658ccbc5e481e5f67b65b1dfa2b095"
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb","KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb","KalosCyllage.rb","KalosCyllageField.rb","KalosGeosenge.rb","KalosReflection.rb","KalosRoute12Surf.rb",coast.RUNTIME,rail.RUNTIME,"KalosCoumarineGym.rb",r13.RUNTIME,power.RUNTIME,gen.RUNTIME,north.RUNTIME,tower.RUNTIME,trail.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
TRAIL="R14"
SCOPE=(TRAIL,)
START=(17,27)
PROOF="KALOS_WINDOWS_R14_TRAINERS_NATIVE_OK:AUTHORED_NASH_AND_ANINA_THREE_REAL_KOS_4128_UNIQUE_PAYOUTS_DRY_RETURN"
DIR={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}

def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))

def city_palette(source,stock):
    sheets,graphics,packed=w.palettes(source,stock)
    clones=loads(packed)[:len(stock)+1]
    need(clones[:-1]==stock and sheets["5"][0]==len(stock),"Original Windows palettes changed")
    used=set()
    for item in clones[-1:]:
        a=item.attrs
        used.add("Graphics/Tilesets/"+w.text(a["@tileset_name"])+".png")
        used.update("Graphics/Autotiles/"+w.text(x)+".png" for x in a["@autotile_names"] if w.text(x))
    return {"5":sheets["5"]},{k:graphics[k] for k in sorted(used)},serialize(clones)

def geometry(sheets,ids,tiles,graphics):
    need(set(ids)=={TRAIL},"Wrong single-map R14 trainer scope")
    layouts=w.opening_layouts(laverre_trail_mode=True)
    spec=layouts[TRAIL]
    need(spec["kanto_map_role"]=="5","Authored R14 outside palette changed")
    water=trail.water_cells(TRAIL)
    spec,sheet,proof=surf.water_layout(spec,sheets["5"],loads(tiles),ROOT,
         lambda _,name:graphics[name],cells=water)
    need(len(water)==124 and proof["tile"]==1072 and proof["terrain_tag"]==6,
         "Exact native Route 14 pond tags changed")
    obj,dry=w.native_map(spec,sheet)
    ports=w.ports_for(TRAIL,layouts,dry)
    need(not water & dry and {p["target"] for p in ports}=={"LAVERRE_ENTRADA","LUMIOSE_NORTE"},
         "Original dry route or endpoints changed")
    npcs=trail.bind(obj,TRAIL,dry,ports,w.SPRITE)
    ground=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
    need(set(obj.attrs["@events"])=={3101,3102,3103,3104},"Unexpected route event or mounted frontier")
    rows=[]; at=START; ix=ids[TRAIL]
    def approach(to):
        nonlocal at
        rows.extend(("W",ix,*pos,d) for pos,d in w.walk(at,to,ground)); at=to
    for point,event,ops in (((15,17),3102,("N","R")),((24,13),3103,("A","S"))):
        approach(point)
        rows.extend((op,ix,*at,event,8) for op in ops)
    approach(START)
    need(dict(Counter(row[0] for row in rows))==dict(W=46,N=1,R=1,A=1,S=1),
         "Exact native route path to Nash and Anina changed")
    return {f"Map{ix:03d}.rxdata":serialize(obj,w.EVENT_CLASSES)},rows

def trainers_pbs(game,ids):
    original=trail.fragments(game,ids)
    ranger,hexer="BLUE_KALOS_R14_RANGER","BLUE_KALOS_R14_HEX"
    need(trail.TRAINERS==((ranger,"Nash",(("GOOMY",38,"male"),)),
                        (hexer,"Anina",(("LITWICK",34,"female"),("HAUNTER",34,"female")))) and
         trail.TYPES[ranger][1:]==("Male",80) and trail.TYPES[hexer][1:]==("Female",32),
         "Exact authored Nash/Anina identities or payout changed")
    def scoped(raw,keys):
        body=raw.decode("utf-8")
        headers=list(re.finditer(r"(?m)^\[([^\r\n\]]+)\][ \t]*$",body))
        found={}
        for i,m in enumerate(headers):
            if m[1] not in keys: continue
            need(m[1] not in found,"Duplicate R14 trainer section")
            found[m[1]]=body[m.start():headers[i+1].start() if i+1<len(headers) else len(body)]
        need(found.keys()==keys,"Missing exact R14 trainer section")
        return "".join(found.values()).encode()
    _,types,trainers=trail.PBS_NAMES
    return {types:scoped(original[types],{ranger,hexer}),
            trainers:scoped(original[trainers],{f"{ranger},Nash,0",f"{hexer},Anina,0"})}


HOOK=r"""    begin
      load "Data/r14-trainers-windows-qa.rb"
      KalosR14TrainersWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/r14-trainers-windows-error.txt", errors.join("\nCAUSE: "))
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
    need(w.git_blob(source)==HARNESS_BLOB,"Exact native Route 14 trainers harness changed: "+HARNESS)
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
        "scripts/regions/KalosOpeningStory.rb":"c068b45564836a16d4d8245a804c90b5de80c44f",
        "scripts/regions/kalos_laverre_trail.py":"c764a32ba9daaae4a223825ea979f23b74e67c96",
        "scripts/regions/KalosLaverreTrail.rb":"1d75e14c35f006305218a7ad27968e0ce7cbdc96",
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
        need(w.git_blob(read(ROOT,name))==blob,"Exact Route 14 trainers source changed: "+name)
    harness=native_harness()
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=city_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids,tiles,graphics)
    pbs=trainers_pbs(game,ids)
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
    with (data/"r14-trainers-windows-qa.rb").open("xb") as f:
        f.write(harness)
    with (data/"r14-trainers-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"r14-trainers-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows R14 Trainers QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_R14_TRAINERS_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
