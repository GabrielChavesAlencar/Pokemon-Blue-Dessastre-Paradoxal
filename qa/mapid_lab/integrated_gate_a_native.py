"""Gate A native traversal of Kanto and Johto on GitHub-hosted Windows only."""
import json
from hashlib import sha256
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib
from kanto_remap_audit import ROOT,need
from kanto_reindexed_k06 import MARKER as STRUCTURE
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

MARKER="MAPID_INTEGRATED_IA02_NATIVE_KANTO_JOHTO_SAME_PROCESS_OK"
B_MARKER="MAPID_INTEGRATED_IB03_ALL_990_NATIVE_LOADS_OK"
B_STRUCTURE="MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK"
B_SKIP={"Data/blue-mapid-ur03-config.dat","Data/blue-mapid-ur03-story.rb",
        "PBS/encounters_blue_mapid_ur03.txt","Data/blue-mapid-klr05-ids.txt"}
REGION=Path("Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb")
FILES=("KantoNativeCheck.rb","KantoK03ENativeCheck.rb","KantoK05CityNativeCheck.rb",
       "blue-mapid-compile-geography.rb","blue-mapid-ia02.rb")
from kanto_reindexed_k06_native import render_gate
from integrated_gate_a import MARKER as COMPOSED, CONTROL, read_map_data
from verify_fixture import loads
from hoenn_lab_inventory import DIVE, HEADER, fetch as fetch_hoenn, read_entries as hoenn_entries

def inject(raw, extended, hoenn, unova, kalos):
    obj=Marshal(raw);rows=obj.read()
    main=[r for r in rows if r[1]==b"Main"]
    need(obj.i==len(raw) and len(main)==1,"unexpected scripts archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    point="    Game.set_up_system"
    need(script.count(point)==1,"cannot inject scoped fixture after native compiler")
    fixtures = FILES + (("blue-mapid-ib03.rb",) if extended else ())
    if hoenn:
        fixtures += ("blue-mapid-ib04-hoenn.rb",)
    if unova:
        fixtures += ("blue-mapid-ib04-unova-helpers.rb","blue-mapid-ib04-unova.rb")
    if kalos:
        fixtures += ("blue-mapid-ib04-kalos-helpers.rb","blue-mapid-ib04-kalos.rb")
    calls='\n'.join(f'      load "Data/{f}"' for f in fixtures)
    body='''    begin
'''+calls+'''
      nonce=ENV.fetch("BLUE_MAPID_KR04D_NONCE")
      raise "native reindexed fixture environment absent" unless nonce.match?(/\\A[0-9a-f]{24}\\z/)
      spawn=BlueRegionStart.kanto_spawn
      compact=BlueRegionStart.kanto_compact_maps(spawn)
      integrated=BlueRegionStart.kanto_integrated?
      needed=["Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/encounters_kanto.txt",
        "PBS/trainers_kanto.txt","PBS/trainer_types_kanto.txt","PBS/map_metadata_kanto.txt",
        "PBS/map_connections_kanto.txt","Data/blue-kanto-locale.dat","Data/blue-kanto-npc-dialogues.dat",
        "Data/blue-kanto-pewter-route3-gate.txt","Data/blue-kanto-pewter-mom-sprite.txt",
        "Data/blue-kanto-viridian-route2-line.txt","Data/blue-kanto-silph-floors.txt",
        "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"]
      missing=needed.reject { |name| File.file?(name) }
      unless compact && compact.size==182 && integrated
        source=BlueRegionStart.method(:kanto_compact_maps).source_location
        condition=(File.binread("Data/blue-mapid-kr04d-gate.txt") if File.file?("Data/blue-mapid-kr04d-gate.txt"))
        raise "runtime K06 gate status: spawn=#{spawn.inspect} compact=#{compact&.size.inspect} integrated=#{integrated.inspect} missing=#{missing.inspect} source=#{source.inspect} failed_label=#{condition.inspect}"
      end
      BlueMapIDComposedQA.run
      all = defined?(BlueMapIDIntegratedLoads) ? BlueMapIDIntegratedLoads.run : nil
      dive = defined?(BlueMapIDIntegratedHoenn) ? BlueMapIDIntegratedHoenn.run : nil
      opening = defined?(BlueMapIDIntegratedUnova) ? BlueMapIDIntegratedUnova.run : nil
      kalos = defined?(BlueMapIDIntegratedKalos) ? BlueMapIDIntegratedKalos.run : nil
      total = all ? all.size : 463
      proof = ["#{nonce}", "'''+(B_MARKER if extended else MARKER)+'''", total, 348, 352, 348, 1001, 1000, 1001]
      if all
        proof.concat(all)
        save_data([RPG::AudioFile.new("Exit Door",80,100),Tone.new(-255,-255,-255),Tone.new(0,0,0)],
                  "Data/blue-mapid-ib03-door-cues.rxdata")
      end
      proof.concat(dive) if dive
      proof.concat(opening) if opening
      proof.concat(kalos) if kalos
      File.binwrite("Data/blue-mapid-ia02-native.txt", proof.join(","))
      puts proof[1]
    rescue Exception => error
      File.write("Data/blue-mapid-ia02-native-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(point,body+point).encode("utf8")))
    return b"\x04\x08"+dump(rows)

def compose(game,tmp):
    doc=json.loads((tmp/"blue-mapid-ia01.json").read_text(encoding="utf8"))
    need(doc["marker"]==COMPOSED and doc["maps"]==463 and doc["johto_audited_connections"]==42,
         "missing verified composition")
    stage=tmp/"blue-mapid-ia01-stage"
    files=doc["staged_sha256"]
    need(set(files)=={p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() or p.is_symlink()},
         "composition file inventory drift")
    for rel,digest in files.items():
        raw=read_map_data(stage,rel)
        dest=game/rel
        need(sha256(raw).hexdigest()==digest and dest.resolve().is_relative_to(game) and not dest.is_symlink()
             and (dest.is_file() if rel in CONTROL else not os.path.lexists(dest)),
             "composition file digest or ownership mismatch: "+rel)
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open("wb" if rel in CONTROL else "xb") as f:
            f.write(raw)
    edges=json.loads((tmp/"blue-mapid-jr06a.json").read_text(encoding="utf8"))
    rows=(tmp/"blue-mapid-jr06a-connections.txt").read_bytes()
    need(sha256(rows).hexdigest()==edges["extended_pbs_sha256"],"Johto graph digest drift")
    with (game/"Data/blue-mapid-ia02-johto-connections.txt").open("xb") as f:
        f.write(rows)

def extend(game,tmp):
    doc=json.loads((tmp/"blue-mapid-ib02.json").read_text(encoding="utf8"))
    need(doc["marker"]==B_STRUCTURE and doc["maps_indexed"]==990 and doc["stock_unchanged"]==207,
         "missing IB02 structure verification")
    stage=tmp/"blue-mapid-ib02-stage"
    files=doc["staged_sha256"]
    physical={p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() or p.is_symlink()}
    need(set(files)==physical and B_SKIP <= physical,"unexpected IB02 stage inventory")
    former=loads((game/"Data/MapInfos.rxdata").read_bytes())
    new_ids=set(range(2000,2211))|set(range(3000,3144))|set(range(4000,4007))|set(range(5000,5165))
    post=loads(read_map_data(stage,"Data/MapInfos.rxdata"))
    need(set(post)==set(former)|new_ids and len(post)==990 and set(former).isdisjoint(new_ids)
         and all(post[n]==v for n,v in former.items()),"merged index changed the proven Gate A maps")
    expected={}
    for rel,digest in files.items():
        raw=read_map_data(stage,rel)
        need(sha256(raw).hexdigest()==digest,"unexpected IB02 stage digest: "+rel)
        if rel in B_SKIP:
            # This is only the all-map load witness; the fieldwork and
            # encounter code are activated in a separately witnessed round.
            continue
        dest=game/rel
        need(dest.resolve().is_relative_to(game) and not dest.is_symlink()
             and (dest.is_file() if rel in CONTROL else not os.path.lexists(dest)),
             "unsafe or preoccupied Gate B file: "+rel)
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open("wb" if rel in CONTROL else "xb") as f:
            f.write(raw)
        expected[rel]=digest
    index=sorted(post)
    with (game/"Data/blue-mapid-ib03-index.txt").open("x",encoding="ascii") as f:
        f.write(",".join(map(str,index)))
    return index, expected


def event_paths(left,right,path="@events"):
    if left==right:
        return []
    if type(left) is not type(right):
        return [(path,type(left).__name__,type(right).__name__)]
    if hasattr(left,"attrs") and hasattr(right,"attrs") and left.name==right.name:
        return event_paths(left.attrs,right.attrs,path+"<"+left.name+">")
    if isinstance(left,dict):
        result=[]
        for k in sorted(left.keys()|right.keys(),key=str):
            name=f"{path}[{k}]"
            if k not in left or k not in right:
                v=left[k] if k in left else right[k]
                def describe(item):
                    from server.ruby_marshal import RubyObject
                    if isinstance(item,RubyObject):
                        return f"{item.name}:{sorted(item.attrs)}"
                    return repr(item)[:300]
                result.append((name,describe(v) if k in left else "<absent>",describe(v) if k in right else "<absent>"))
            else:
                result.extend(event_paths(left[k],right[k],name))
        return result
    if isinstance(left,list):
        result=[] if len(left)==len(right) else [(path+".length",len(left),len(right))]
        for n,(x,y) in enumerate(zip(left,right)):
            result.extend(event_paths(x,y,f"{path}[{n}]"))
        return result
    return [(path,repr(left)[:220],repr(right)[:220])]


def verify_compiled_unova_doors(before,after,cues):
    from copy import deepcopy
    from server.ruby_marshal import RubyObject
    expected=deepcopy(before)
    sound,dark,clear=cues
    cmd=lambda code,indent,params: RubyObject("RPG::EventCommand",
         {"@code":code,"@indent":indent,"@parameters":params})
    compiled=[]
    for eid,event in expected.attrs["@events"].items():
        for page in event.attrs["@pages"]:
            original=page.attrs["@list"]
            if [entry.attrs["@code"] for entry in original]!=[201,0]:
                # Guarded transfers and story scripts must stay byte-content
                # identical, not be absorbed into an animation tolerance.
                continue
            transfer,stop=original
            params=transfer.attrs["@parameters"]
            need(len(params)==6 and params[0]==0 and 4000<=params[1]<=4006 and params[5]==0,
                 "unreviewed original Unova transfer")
            params[5]=1  # Engine uses explicit fade instead of native fade.
            indent=transfer.attrs["@indent"]
            page.attrs["@list"]=[cmd(250,indent,[sound]),cmd(223,indent,[dark,6]),
                                 cmd(106,indent,[8]),transfer,cmd(223,indent,[clear,6]),stop]
            compiled.append(eid)
    return compiled if expected==after else None


H_MARKER="MAPID_INTEGRATED_IB04_HOENN_DIVE_124_NATIVE_ROUNDTRIP_OK"
H_PROOF=(2002,2003,2002,10,3)

def stage_hoenn(game, runner):
    ledger,_=hoenn_entries()
    raw=fetch_hoenn("PBS/map_metadata.txt",ledger)
    rows=HEADER.split(raw)
    ids=list(map(int,rows[1::2]))
    need(len(ids)==len(set(ids)),"duplicate Hoenn metadata sections")
    official=dict(zip(ids,rows[2::2],strict=True))
    need(DIVE.findall(official[144])==[b"257"] and 257 in official,"original Route 124 Dive relationship differs")
    candidate=json.loads((ROOT/"qa/mapid_lab/hoenn_lab_candidate.json").read_text(encoding="utf8"))
    owner={r["source_id"]:r["id"] for r in candidate["maps"] if r["origin"]=="author"}
    need((owner[144],owner[257])==(2002,2003),"Hoenn Dive candidate IDs differ")
    target=game/"Data/blue-mapid-ib04-hoenn-metadata.txt"
    with target.open("x",encoding="ascii",newline="\n") as f:
        f.write("[2002]\nName = Route 124 [QA]\nDiveMap = 2003\n[2003]\nName = Route 124 Underwater [QA]\n")
    with (game/"Data/blue-mapid-ib04-hoenn.rb").open("xb") as f:
        f.write((ROOT/"qa/mapid_lab/integrated_gate_b_hoenn.rb").read_bytes())

U_MARKER="MAPID_INTEGRATED_IB04_UNOVA_OPENING_12_NATIVE_LEGS_OK"
U_PROOF=(12,7,1,1)

def stage_unova_witness(game, runner):
    stage=runner/"blue-mapid-ib02-stage"
    proof=json.loads((runner/"blue-mapid-ib02.json").read_text(encoding="utf8"))
    for source,target in (("Data/blue-mapid-ur03-config.dat","blue-mapid-ur03-config.dat"),
                          ("Data/blue-mapid-ur03-story.rb","blue-mapid-ur03-story.rb"),
                          ("PBS/encounters_blue_mapid_ur03.txt","blue-mapid-ib04-unova-encounters.txt")):
        raw=read_map_data(stage,source)
        need(sha256(raw).hexdigest()==proof["staged_sha256"][source],"Unova witness source not verified")
        with (game/"Data"/target).open("xb") as f:
            f.write(raw)
    original=(ROOT/"qa/mapid_lab/unova_lab_native_fieldwork.rb").read_text(encoding="utf8")
    stop=original.index("  def self.reload_here")
    helpers=original[:stop].replace("module BlueMapIDComposedQA","module BlueMapIDUnovaWalk",1)+"end\n"
    with (game/"Data/blue-mapid-ib04-unova-helpers.rb").open("x",encoding="utf8") as f:
        f.write(helpers)
    with (game/"Data/blue-mapid-ib04-unova.rb").open("xb") as f:
        f.write((ROOT/"qa/mapid_lab/integrated_gate_b_unova.rb").read_bytes())


K_MARKER="MAPID_INTEGRATED_IB04_KALOS_OPENING_20_NATIVE_LEGS_OK"


def stage_kalos_witness(game, runner, mounted):
    doc=json.loads((runner/"blue-mapid-ib04k-preflight.json").read_text(encoding="utf8"))
    need(doc["marker"]=="MAPID_INTEGRATED_IB04K_20_DOORS_MATCH_990_MAP_COMPOSITION" and
         doc["opening_maps"]==11 and doc["doors"]==20,"missing exact Kalos structural proof")
    names={f"Data/Map{i}.rxdata" for i in range(5000,5011)}
    need(set(doc["maps"])==names,"invalid Kalos overlay ownership")
    source=runner/"blue-mapid-ib04k-overlay"
    target=game/"Data/blue-mapid-ib04k-overlay"
    target.mkdir()
    expected={}
    for rel, row in sorted(doc["maps"].items()):
        name=Path(rel).name
        raw=read_map_data(source,name)
        digest=sha256(raw).hexdigest()
        need(digest==row["projected_sha256"] and row["original_sha256"]==mounted[rel],
             "Kalos overlay not bound to the integrated baseline")
        with (target/name).open("xb") as f:
            f.write(raw)
        expected[rel]=digest
    config=read_map_data(source,"config.dat")
    need(sha256(config).hexdigest()==doc["config_sha256"],"Kalos config changed")
    with (target/"config.dat").open("xb") as f:
        f.write(config)
    helpers=(ROOT/"qa/mapid_lab/kalos_lab_native_opening_doors.rb").read_text(encoding="utf8")
    helpers=helpers[:helpers.index("  def self.run")].replace("BlueMapIDComposedQA","BlueMapIDKalosWalk")
    with (game/"Data/blue-mapid-ib04-kalos-helpers.rb").open("x",encoding="utf8") as f:
        f.write(helpers+"end\n")
    with (game/"Data/blue-mapid-ib04-kalos.rb").open("xb") as f:
        f.write((ROOT/"qa/mapid_lab/integrated_gate_b_kalos.rb").read_bytes())
    return expected


def run(game,prior,mesa,receipt,extended=False,hoenn=False,unova=False,kalos=False):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    game=game.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==
         "refs/heads/feature/mapid-windows-integrado" and game==(ROOT/".blue-work/kanto-mapid-reindexed-182").resolve()
         and receipt.resolve().parent==runner and not receipt.exists(),"invalid Lab runtime root")
    st=json.loads(prior.read_text(encoding="utf8"))
    need(st["marker"]==STRUCTURE and st["total_candidate_maps"]==182,"missing isolated K06 structure receipt")
    compose(game,runner)
    index, mounted = extend(game,runner) if extended else ([],{})
    result_marker=B_MARKER if extended else MARKER
    if hoenn:
        stage_hoenn(game,runner)
    if unova:
        stage_unova_witness(game,runner)
    kalos_hashes=stage_kalos_witness(game,runner,mounted) if kalos else {}
    total=990 if extended else 463
    c=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf8"))
    expected={r["source_id"]:r["candidate_id"] for r in c["maps"].values()}
    expected.update({r["source_id"]:r["candidate_id"] for r in c["supplements"]["k06_celadon_services"]["maps"].values()})
    install=game/"Data/blue-kanto-install.json"
    marker=json.loads(install.read_text(encoding="utf8"))
    actual={int(sid):v for sid,v in marker["maps"].items()}
    need(expected==actual and marker["lab_only"] is True and marker["content_stage"]=="K06_CELADON_SERVICES_CI",
         "missing exact Lab stage marker")
    # Switch the disposable copy to integrated mode, preserving the pilot
    # manifest separately. The runtime marker still binds to all exact IDs.
    pilot=game/"Kanto pilot.json"; saved=game/"lab-pilot-predecessor.json"
    need(pilot.is_file() and not saved.exists(),"invalid pilot-to-integrated test input")
    # Normal install_kanto.manifest uses this exact generated locale as
    # Data/blue-kanto-locale.dat. A standalone pilot only has the source name.
    locale_src=game/"Data/blue-pt-br.dat"
    locale_dest=game/"Data/blue-kanto-locale.dat"
    need(locale_src.is_file() and not locale_src.is_symlink() and not os.path.lexists(locale_dest),
         "expected integrated locale source missing or target occupied")
    locale_raw=locale_src.read_bytes()
    need(locale_raw[:2]==b"\x04\x08" and len(locale_raw)>64,"generated locale is not valid Ruby data")
    with locale_dest.open("xb") as f:
        f.write(locale_raw)
    need(locale_dest.read_bytes()==locale_raw,"generated Kanto locale copy differs")
    pilot.rename(saved)
    install.write_text(json.dumps({"schema":1,"source":"Essentials FRLG 21.1",**marker}),encoding="utf8")
    source=(ROOT/"scripts/battle_polish/RegionStart.rb").read_text(encoding="utf-8-sig")
    actual_src=(game/REGION).read_text(encoding="utf-8-sig")
    need(actual_src==source,"runtime's stock RegionStart bytes do not match repository")
    ruby,labels=render_gate(source,expected)
    (game/REGION).write_text(ruby,encoding="utf8")
    for f in FILES:
        target=game/"Data"/f
        need(not target.exists(),"native fixture already staged")
        if f=="blue-mapid-ia02.rb":
            src=ROOT/"qa/mapid_lab/integrated_gate_a_native.rb"
        elif f=="blue-mapid-compile-geography.rb":
            src=ROOT/"scripts/mapid_windows/CompileGeography.rb"
        else:
            src=ROOT/"scripts/regions"/f
        target.write_bytes(src.read_bytes())
    if extended:
        with (game/"Data/blue-mapid-ib03.rb").open("xb") as f:
            f.write((ROOT/"qa/mapid_lab/integrated_gate_b_native.rb").read_bytes())
    native_stage=game/"Data/blue-mapid-ib04-unova-trace.txt"
    scripts=game/"Data/Scripts.rxdata"; scripts.write_bytes(inject(scripts.read_bytes(),extended,hoenn,unova,kalos))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p=mesa/"x64"/f
        if p.is_file():
            shutil.copy2(p,game/f)
    need((game/"opengl32.dll").is_file(),"missing verified Mesa")
    profile=runner/"blue-mapid-ia02-profile";profile.mkdir()
    for p in ("appdata","local","home"):
        (profile/p).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
        BLUE_MAPID_KR04D_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    proof=game/"Data/blue-mapid-ia02-native.txt"
    error=game/"Data/blue-mapid-ia02-native-error.txt"
    trace=game/"Data/blue-kanto-k05-city-stage.txt"
    need(not any(x.exists() for x in (proof,error,trace)),"stale proof")
    for i in (1,2):
        log=profile/f"game-{i}.log"
        with log.open("xb") as f:
            proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            try:
                status=proc.wait(timeout=300 if kalos else (160 if unova else (420 if extended else 180)))
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();status="timeout"
        tail=log.read_text(encoding="utf8",errors="replace")[-6000:]
        if error.exists():
            detail=error.read_text(encoding="utf8",errors="replace")[-9000:]
            gate=game/"Data/blue-mapid-kr04d-gate.txt"
            if gate.is_file():
                mark=int(gate.read_text(encoding="ascii"))
                detail+="\nExact readiness condition: "+labels.get(mark,"unknown guard")
            native_tail=native_stage.read_text(encoding="utf8",errors="replace")[-3500:] if native_stage.is_file() else "No Unova phase logged."
            raise RuntimeError(f"Game.exe {status}\n{detail}\n{native_tail}\n{tail}")
        if proof.exists():
            expected=[nonce,result_marker,total,348,352,348,1001,1000,1001,*index]
            if hoenn:
                expected.extend(H_PROOF)
            if unova:
                expected.extend(U_PROOF)
            if kalos:
                expected.extend((20,11,5000))
            witness=",".join(map(str,expected))
            need(status==0 and proof.read_text(encoding="ascii")==witness,"native receipt mismatch")
            break
        if i==2 or status!=0:
            native_tail=native_stage.read_text(encoding="utf8",errors="replace")[-3500:] if native_stage.is_file() else "No Unova phase logged."
            raise RuntimeError(f"no same-process native receipt ({status})\n"+native_tail+"\n"+tail+
                 (trace.read_text(encoding="utf8",errors="replace")[-4000:] if trace.exists() else ""))
    need((game/"Data/PluginScripts.rxdata").is_file() and not (game/"Data/blue-compile-request.txt").exists(),
         "native compiler marker remains pending")
    stock=ROOT/"game/Data"
    base_maps=[p for p in stock.glob("Map[0-9]*.rxdata")]
    need(len(base_maps)==207 and all(sha256(p.read_bytes()).digest()==sha256((game/"Data"/p.name).read_bytes()).digest()
        for p in base_maps),"original map bytes differ after native exercise")
    need(not any(p.name.lower().startswith(("game", "file ")) for p in profile.rglob("*.rxdata")),
         "unexpected personal or test save in Gate A")
    controls_reencoded=[]
    compiled_doors={}
    if extended:
        cues=loads(read_map_data(game,"Data/blue-mapid-ib03-door-cues.rxdata"))
        stage=runner/"blue-mapid-ib02-stage"
        for rel,digest in kalos_hashes.items():
            need(sha256(read_map_data(game,rel)).hexdigest()==digest,"Kalos mounted map bytes differ: "+rel)
        changes=[n for n,d in mounted.items() if sha256(read_map_data(game,n)).hexdigest()!=kalos_hashes.get(n,d)]
        if changes:
            print("IB03_NATIVE_DIFF_PATHS", json.dumps(sorted(changes)), flush=True)
        unova={"Data/Map%d.rxdata"%n for n in range(4000,4007)}
        need(set(changes)<=CONTROL|unova, "unexpected bytes changed during native probe: "+repr(changes))
        failures={}
        for name in sorted(changes):
            before=loads(read_map_data(stage,name))
            after=loads(read_map_data(game,name))
            if before==after:
                controls_reencoded.append(name)
                continue
            if name in unova and getattr(before,"name",None)==getattr(after,"name",None)=="RPG::Map":
                doors=verify_compiled_unova_doors(before,after,cues)
                if doors:
                    compiled_doors[name]=doors
                    continue
            if hasattr(before,"attrs") and hasattr(after,"attrs"):
                detail=sorted(k for k in before.attrs.keys()|after.attrs.keys()
                              if before.attrs.get(k)!=after.attrs.get(k))
                if "@tileset_id" in detail:
                    detail.append(f"palette:{before.attrs['@tileset_id']}=>{after.attrs['@tileset_id']}")
                if "@events" in detail:
                    events_before,events_after=before.attrs["@events"],after.attrs["@events"]
                    diff=event_paths(events_before,events_after)
                    detail.append({"change_count":len(diff),"event_diffs":diff[:30]})
                failures[name]=detail
            elif isinstance(before,dict) and isinstance(after,dict):
                failures[name]=[len(before),len(after),sorted(
                    k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))[:20]]
            elif isinstance(before,list) and isinstance(after,list):
                changed=[i for i,(v,w) in enumerate(zip(before,after)) if v!=w]
                fields={i: sorted(k for k in before[i].attrs.keys()|after[i].attrs.keys()
                                 if before[i].attrs.get(k)!=after[i].attrs.get(k))
                        for i in changed[:20] if hasattr(before[i],"attrs") and hasattr(after[i],"attrs")}
                failures[name]=[len(before),len(after),changed[:20],fields]
            else:
                failures[name]="unexpected types"
        if failures:
            print("IB03_NATIVE_TYPED_DIFFERENCES",json.dumps(failures,sort_keys=True),flush=True)
        need(not failures,"native rewrites changed decoded map/palette data")
        need(set(compiled_doors)==unova and sum(map(len,compiled_doors.values()))==11,
             "expected exactly the 11 standard compiled door effects")
        print("IB03_APPROVED_NATIVE_DOOR_EFFECTS",json.dumps(compiled_doors,sort_keys=True))
    receipt.write_text(json.dumps({"marker":result_marker,"maps_indexed":total,"stock_unchanged":207,
        "native_map_loads":len(index),"ordered_native_index":index,"files_reencoded_without_data_changes":controls_reencoded,
        "unova_standard_door_effects":compiled_doors,
        "same_process":True,"native_roundtrips":[[348,352,348],[1001,1000,1001]],
        "johto_native_compiled_edges":42,"save_migration":False,"cross_region_travel":False,
        "hoenn_dive":list(H_PROOF) if hoenn else None,
        "unova_opening":{"legs":12,"maps":7,"cold_gate":True,"native_encounter_table":True} if unova else None,
        "kalos_opening":{"legs":20,"maps":11,"returned_to":5000} if kalos else None,
        "published":False},indent=2)+"\n",encoding="utf8")
    print(result_marker,f"maps={total} stock=207 native_loads={len(index)} Kanto=348/352/348 Johto=1001/1000/1001")
    if hoenn:
        print(H_MARKER,"2002/2003/2002 xy=10,3")
    if unova:
        print(U_MARKER,"legs=12 maps=7 cold_gate=1 native_encounter_table=1")

    if kalos:
        print(K_MARKER,"legs=20 maps=11 returned=5000")

if __name__=="__main__":
    extra=sys.argv[5:]
    need(extra in ([],["--all-990"],["--all-990","--hoenn-dive"],
         ["--all-990","--hoenn-dive","--unova-opening"],
         ["--all-990","--hoenn-dive","--unova-opening","--kalos-opening"]),"unrecognized proof scope")
    run(*(Path(x) for x in sys.argv[1:5]),extended=bool(extra),hoenn="--hoenn-dive" in extra,
        unova="--unova-opening" in extra,kalos="--kalos-opening" in extra)
