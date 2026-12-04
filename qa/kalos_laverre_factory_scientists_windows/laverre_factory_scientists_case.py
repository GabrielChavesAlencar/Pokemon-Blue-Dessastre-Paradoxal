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
import kalos_laverre_trail as trail
import kalos_laverre_services as services
import kalos_laverre_gym as gym
import kalos_ball_factory as factory

ROOT=w.ROOT
HARNESS="qa/kalos_laverre_factory_scientists_windows/check_laverre_factory_scientists.rb"
HARNESS_BLOB="a50393734be319351753fe930dfc749cb28999f7"
RUNTIME=("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb","KalosConnecting.rb","KalosAmbrette.rb","KalosGlittering.rb","KalosCyllage.rb","KalosCyllageField.rb","KalosGeosenge.rb","KalosReflection.rb","KalosRoute12Surf.rb",coast.RUNTIME,rail.RUNTIME,"KalosCoumarineGym.rb",r13.RUNTIME,power.RUNTIME,gen.RUNTIME,north.RUNTIME,tower.RUNTIME,trail.RUNTIME,services.RUNTIME,gym.RUNTIME,factory.RUNTIME)
REGIONS_RUBY=w.REGIONS_RUBY
SLOT=w.SLOT
read,need,loads,serialize,ruby=w.read,w.need,w.loads,w.serialize,w.ruby
canonical_configs,checked_stock,extract=w.canonical_configs,w.checked_stock,w.extract
compiled_map_refs,region_data=w.compiled_map_refs,w.region_data
YARD,FLOOR="FABRICA_POKEBOLAS_PATIO","FABRICA_POKEBOLAS_PRODUCAO"
OFFICE="FABRICA_POKEBOLAS_COMANDO"
SCOPE=(YARD,FLOOR,OFFICE)
START=(14,18)
PROOF="KALOS_WINDOWS_LAVERRE_FACTORY_SCIENTISTS_NATIVE_OK:ORIGINAL_CONTACT_MISMATCH_ISOLATED_FIX_REAL_SERENA_AND_TWO_SCIENTIST_KOS_CLEANUP_RETURN"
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
    need(set(ids)==set(SCOPE) and len(set(ids.values()))==3,"Wrong isolated Laverre Factory Scientists scope")
    layouts=w.opening_layouts(ball_factory_mode=True)
    maps,links,ground={},{},{}
    for area in SCOPE:
        spec=layouts[area]
        role=spec["kanto_map_role"]
        need(role==("5" if area==YARD else "7"),"Authored Laverre Factory Scientists palette changed")
        obj,dry=w.native_map(spec,sheets[role]); ports=w.ports_for(area,layouts,dry)
        for p in ports:
            target=p["target"]
            if target not in ids:
                continue
            page=w.event_page(warp=(ids[target],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,target) in factory.GATES:
                factory.gate(page,factory.GATES[area,target][0])
            x,y=p["trigger"]; event=p["event"]
            obj.attrs["@events"][event]=ruby("RPG::Event",id=event,x=x,y=y,
                  name=f"Kalos Portal {target}".encode("ascii"),pages=[page])
            links[area,target]=p
        npcs=factory.bind(obj,area,dry,ports,w.SPRITE)
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-{tuple(e["tile"]) for e in npcs}
        maps[f"Map{ids[area]:03d}.rxdata"]=serialize(obj,w.EVENT_CLASSES)
    expected={(YARD,FLOOR):(1,(14,9),(14,10),[15,19],8),
              (FLOOR,YARD):(2,(15,20),(15,19),[14,10],2),
              (FLOOR,OFFICE):(1,(15,0),(15,1),[12,13],8),
              (OFFICE,FLOOR):(1,(12,14),(12,13),[15,1],2)}
    need({k:(p["event"],p["trigger"],p["standing"],p["arrival"],p["arrival_direction"])
          for k,p in links.items()}==expected,"Exact original Factory office doors changed")
    rows=[]; area,at=YARD,START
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
    portal("T",FLOOR)
    portal("T",OFFICE)
    move((7,7)); rows.extend((op,ids[area],*at,3402,8) for op in ("O","C","B","R"))
    move((17,7)); rows.append(("Q",ids[area],*at,3403,8))
    portal("T",FLOOR)
    portal("T",YARD)
    move(START)
    return maps,rows

SOURCE_PAIR_BLOB="c1641c09bb2da88525a5c8dc8444f4ff013460fd"
# Historical native diagnostic: explicitly separate the broken baseline from
# the production runtime. This proof can never certify the fixed runtime.
HISTORICAL_FACTORY_RUNTIME="qa/kalos_laverre_factory_scientists_windows/fixtures/KalosBallFactory.before-production-fix.rb"
PAIR_RUNTIME="KalosBallFactoryPairCandidate.rb"
CONTACT_FIX=((b'"FLARE_CELOSIA"',b'"KALOS_FACTORY_FLARE_CELOSIA"'),
             (b'"FLARE_BRYONY"',b'"KALOS_FACTORY_FLARE_BRYONY"'))
REGISTRATION_BEFORE=b"""    native.is_a?(Array) && native.length == 4 && native[0] == ally[0] &&
      native[1] == ally[1] && native[3].is_a?(Array) && !native[3].empty?
"""
REGISTRATION_AFTER=b"""    return false unless native.is_a?(Array) && [4,5].include?(native.length)
    type, name, trainer_id, party, items = native
    return false unless type == ally[0] && name == ally[1] && trainer_id.is_a?(Integer) &&
      party.is_a?(Array) && !party.empty? && party.all? { |pokemon| pokemon.is_a?(Pokemon) } &&
      (native.length == 4 || items.is_a?(Array))
    authored = GameData::Trainer.get(*ally).pokemon.map do |pokemon|
      [pokemon[:species],pokemon[:level],pokemon[:form] || 0,pokemon[:gender]]
    end
    actual = party.map { |pokemon| [pokemon.species,pokemon.level,pokemon.form,pokemon.gender] }
    actual.length == authored.length && actual.zip(authored).all? { |a,e|
      a[0,3] == e[0,3] && (e[3].nil? || a[3] == e[3])
    }
"""
REGISTER_BEFORE=b"""        pbRegisterPartner(*ally)
        candidate = global.partner
        return false unless ally_registration?(candidate, ally)
        registered = candidate
"""
REGISTER_AFTER=b"""        begin
          pbRegisterPartner(*ally)
        ensure
          # The native registration is synchronous; capture its write before validation.
          registered = global.partner
        end
        return false unless ally_registration?(registered, ally)
"""
CLEANUP_BEFORE=b"""        if (registered ? current.equal?(registered) : ally_registration?(current, ally))
"""
CLEANUP_AFTER=b"""        # A later replacement remains owned by its originating system.
        if registered && current.equal?(registered)
"""

def pair_candidate(source):
    need(w.git_blob(source)==SOURCE_PAIR_BLOB,"Exact original scientist runtime changed")
    edits=CONTACT_FIX+((REGISTRATION_BEFORE,REGISTRATION_AFTER),(REGISTER_BEFORE,REGISTER_AFTER),
                       (CLEANUP_BEFORE,CLEANUP_AFTER))
    for before,after in edits:
        need(source.count(before)==1 and after not in source,"Exact detached scientist candidate hunk changed")
        source=source.replace(before,after,1)
    return source


def pair_pbs(game):
    original=factory.fragments(game)
    scientist="BLUE_KALOS_FACTORY_SCIENTIST"
    ally="BLUE_KALOS_FACTORY_ALLY_F"
    need(factory.TYPES[scientist]==("Cientista Flare","Female",140) and
         [(kind,name,team) for kind,name,team in factory.TRAINERS if kind=="SCIENTIST"]==
         [("SCIENTIST","Celosia",(("MANECTRIC",41),)),("SCIENTIST","Bryony",(("LIEPARD",41),))],
         "Exact authored scientist roster changed")
    def scoped(raw,keys):
        body=raw.decode("utf-8")
        headers=list(re.finditer(r"(?m)^\[([^\r\n\]]+)\][ \t]*$",body))
        found={}
        for i,m in enumerate(headers):
            if m[1] not in keys: continue
            need(m[1] not in found,"Duplicate scientist/partner PBS identity")
            found[m[1]]=body[m.start():headers[i+1].start() if i+1<len(headers) else len(body)]
        need(found.keys()==keys,"Exact scientist/Serena PBS missing (including MEOWSTIC form 1)")
        return "".join(found.values()).encode()
    types,trainers=factory.PBS_NAMES
    return {types:scoped(original[types],{scientist,ally}),
            trainers:scoped(original[trainers],{f"{scientist},Celosia,0",f"{scientist},Bryony,0",f"{ally},Serena,0"})}


HOOK=r"""    begin
      load "Data/laverre-factory-scientists-windows-qa.rb"
      KalosLaverreFactoryScientistsWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 650] + "\n" +
                  (cursor.backtrace || []).first(18).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/laverre-factory-scientists-windows-error.txt", errors.join("\nCAUSE: "))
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
    need(w.git_blob(source)==HARNESS_BLOB,"Exact native Laverre Factory Scientists harness changed: "+HARNESS)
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
        "scripts/regions/kalos_ball_factory.py":"fb3599324b6c078a03914bc734eb5674f9564584",
        HISTORICAL_FACTORY_RUNTIME:SOURCE_PAIR_BLOB,
        "scripts/regions/kalos_laverre_gym.py":"2504f81943220368c2b4d71683156f4df958fe5d",
        "scripts/regions/KalosLaverreGym.rb":"7139bba376e9165a4a231237863d99bf0814c45f",
        "scripts/regions/kalos_laverre_services.py":"f3fc07a84f39bc0cabecaa6498db06549b424e5a",
        "scripts/regions/KalosLaverreServices.rb":"29416925f5261e69ac4967ab5ee8d48683004ce0",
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
        need(w.git_blob(read(ROOT,name))==blob,"Exact Laverre Factory Scientists source changed: "+name)
    harness=native_harness()
    source=extract(archive,unpack,seven)
    index=loads(read(game,"Data/MapInfos.rxdata"))
    data=game/"Data"
    files=[p.name for p in data.iterdir()]
    need(len(index)==207 and {int(m[1]) for n in files if (m:=SLOT.fullmatch(n))}==set(index),"Stock physical inventory changed")
    ids=aliases(index,files,compiled_map_refs(game))
    sheets,graphics,tiles=city_palette(source,loads(read(game,"Data/Tilesets.rxdata")))
    maps,rows=geometry(sheets,ids)
    pbs=pair_pbs(game)
    baseline=read(ROOT,HISTORICAL_FACTORY_RUNTIME)
    candidate=pair_candidate(baseline)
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
    with (data/PAIR_RUNTIME).open("xb") as file:
        file.write(candidate)
    for filename in RUNTIME:
        with (data/filename).open("xb") as f:
            f.write(baseline if filename==factory.RUNTIME else read(ROOT,f"scripts/regions/{filename}"))
    for filename,source in (("RegionsData.rb",region_data(ROOT)),("Regions.rb",read(ROOT,REGIONS_RUBY))):
        with (data/filename).open("xb") as f:
            f.write(source)
    with (data/"laverre-factory-scientists-windows-qa.rb").open("xb") as f:
        f.write(harness)
    with (data/"laverre-factory-scientists-windows-steps.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(",".join(map(str,r))+"\n" for r in rows))
    with (data/"laverre-factory-scientists-windows-ids.txt").open("x",encoding="ascii",newline="\n") as f:
        f.write("".join(f"{k},{v}\n" for k,v in ids.items()))
    (data/"Scripts.rxdata").write_bytes(patch_scripts(read(game,"Data/Scripts.rxdata")))
    (data/"Tilesets.rxdata").write_bytes(tiles)
    (data/"MapInfos.rxdata").write_bytes(packed)
    mkxp=read(game,"mkxp.json").decode("utf-8-sig")
    need(bool(re.search(r'^\s*{\s*\n',mkxp,re.M)) and not re.search(r'^\s*"dataPath(?:App|Org)"',mkxp,re.M),
         "Original save config unexpectedly uses a custom live namespace")
    mkxp=re.sub(r'^(\s*{)\s*\n',r'\1\n    "dataPathApp": "Kalos Windows Laverre Factory Scientists QA Only",\n    "dataPathOrg": "Isolated QA",\n',mkxp,count=1,flags=re.M)
    (game/"mkxp.json").write_text(mkxp,encoding="utf-8")
    print("KALOS_WINDOWS_LAVERRE_FACTORY_SCIENTISTS_STOCK_OVERLAY",len(maps),dict(Counter(row[0] for row in rows)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
