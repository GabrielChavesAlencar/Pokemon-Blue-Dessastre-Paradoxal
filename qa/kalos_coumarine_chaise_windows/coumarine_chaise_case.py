from pathlib import Path
from collections import Counter
import os,re,sys,zlib
import standalone as w
import kalos_coumarine_coast as coast
import kalos_coumarine_rail as rail
import kalos_coumarine_gym as gym

HERE=Path(__file__).resolve().parent
ROOT=w.ROOT
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb","KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb","KalosCyllage.rb","KalosCyllageField.rb","KalosGeosenge.rb","KalosReflection.rb","KalosRoute12Surf.rb",coast.RUNTIME,rail.RUNTIME,gym.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
HILL,GYM,CANOPY="COUMARINE_ALTA","GINASIO_COUMARINE","COUMARINE_COPA"
SCOPE=(HILL,GYM,CANOPY)
START=(14,22)
PROOF="KALOS_WINDOWS_COUMARINE_CHAISE_NATIVE_OK:REAL_KO_WEST_LATCH_ONCE_CANOPY_CLOSED"
DIR={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}

def aliases(index,files,reserved):
    occupied={int(m[1]) for name in files if (m:=SLOT.fullmatch(name))}
    need(set(index)<=occupied,"A stock map is missing")
    free=sorted(set(range(1,442))-set(index)-occupied-set(reserved)-{276,277,278,279,297,298,299})
    need(len(free)>=len(SCOPE),"No isolated Windows aliases")
    return dict(zip(SCOPE,free[:len(SCOPE)],strict=True))

def gym_palette(source,stock):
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
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==3,"Wrong standalone Coumarine Gym scope")
    layouts=w.opening_layouts(coumarine_gym_mode=True)
    maps,links,ground={},{},{}
    for area in SCOPE:
        spec=layouts[area]; role=spec["kanto_map_role"]
        need(role==("7" if area==GYM else "5"),"Authored gym palette changed")
        obj,dry=w.native_map(spec,sheets[role]); ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            edge=(area,target)
            if edge in gym.GATES:
                gym.gate(page,gym.GATES[edge][0])
            x,y=p["trigger"]; event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,
                   name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[edge]=p
        npcs=rail.bind(obj,area,dry,ports,w.SPRITE)+gym.bind(obj,area,dry,ports,w.SPRITE)
        if area==HILL:
            need([(e["event"],e["tile"],e["name"]) for e in npcs if e["event"]==2101]==
                 [(2101,(27,10),"KALOS_COUMARINE_RIVAL")],"Exact native outdoor rival changed")
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(HILL,GYM):(3,(28,8),(28,9),[14,22],8),(GYM,HILL):(1,(14,23),(14,22),[28,9],2),
              (GYM,CANOPY):(2,(14,2),(14,3),[12,15],8),(CANOPY,GYM):(1,(12,16),(12,15),[14,3],2)}
    need({k:(p["event"],p["trigger"],p["standing"],p["arrival"],p["arrival_direction"])
          for k,p in links.items()}==expected,"Exact native gym doors changed")
    rows=[]; area,at=GYM,START
    def move(to):
        nonlocal at
        rows.extend(("W",ids[area],*pos,d) for pos,d in w.walk(at,to,ground[area])); at=to
    def act(op,event,tile,st):
        move(st)
        d=DIR[tuple(b-a for a,b in zip(at,tile))]
        rows.append((op,ids[area],*at,event,d))
    def portal(target):
        nonlocal area,at
        p=links[area,target]; move(p["standing"])
        d=DIR[tuple(b-a for a,b in zip(at,p["trigger"]))]
        rows.append(("T",ids[area],*at,p["event"],d,ids[target],*p["arrival"],p["arrival_direction"]))
        area,at=target,tuple(p["arrival"])
    act("G",2101,(14,20),(14,21))
    act("F",2102,(7,15),(7,16))
    act("R",2102,(7,15),(7,16))
    act("L",2106,(6,4),(6,5))
    act("S",2106,(6,4),(6,5))
    act("D",2,(14,2),(14,3))
    at=(14,2)
    rows.append(("W",ids[area],*at,2))
    at=(14,3)
    portal(HILL)
    move((27,9))
    return maps,rows


def scope_sections(body, expected):
    text=body.decode("utf-8-sig")
    headers=list(re.finditer(r"(?m)^\[([^\r\n\]]+)\][ \t]*$",text))
    found={}
    for i,m in enumerate(headers):
        key=m[1]
        if key not in expected:
            continue
        need(key not in found,"Duplicate scoped Coumarine trainer section")
        found[key]=text[m.start():headers[i+1].start() if i+1<len(headers) else len(text)]
    need(found.keys()==expected,"Authored Coumarine trainer sections changed")
    return "".join(found.values()).encode("utf-8")


def chaise_pbs(game):
    original=gym.fragments(game)
    need(gym.RANGERS[0]==("BLUE_KALOS_COUMARINE_RANGER_M","Chaise",(("SIMISAGE",32,"male"),)),
         "Author first Coumarine Ranger changed")
    types,trainers=gym.PBS_NAMES
    kind,name,_=gym.RANGERS[0]
    return {types:scope_sections(original[types],{kind}),
            trainers:scope_sections(original[trainers],{f"{kind},{name},0"})}


HOOK=r"""    begin
      load "Data/coumarine-chaise-windows-qa.rb"
      KalosCoumarineChaiseWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/coumarine-chaise-windows-error.txt", errors.join("\nCAUSE: "))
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
        "scripts/regions/KalosCoumarineGym.rb":"7e0968e994300385ecd14100991614c20f2738c1",
        "scripts/regions/kalos_coumarine_gym.py":"2e7d540856680fbfa34deadcfd779af038775c6d",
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
    sheets,graphics,tiles=gym_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    pbs=chaise_pbs(game)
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
    with (data/"coumarine-chaise-windows-qa.rb").open("xb") as f:
        f.write(read(HERE,"check_coumarine_chaise.rb"))
    with (data/"coumarine-chaise-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"coumarine-chaise-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Coumarine Chaise QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_COUMARINE_CHAISE_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
