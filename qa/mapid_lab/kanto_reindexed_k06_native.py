"""Scope the remapped 182-map native K06 proof to the GitHub Lab runner only."""
import json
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

MARKER="MAPID_KANTO_KR04D_REINDEXED_182_NATIVE_CELADON_SERVICES_OK"
REGION=Path("Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb")
FILES=("KantoNativeCheck.rb","KantoK03ENativeCheck.rb","KantoK05CityNativeCheck.rb","KantoK06CeladonNativeCheck.rb")
LEGACY_LINES={
    '    rock_slots = {"86"=>604, "87"=>605, "88"=>606, "90"=>607, "91"=>608}': [86,87,88,90,91],
    '    lavender = ((93..98).to_a + (100..106).to_a).each_with_index.to_h { |sid, index| [sid.to_s,609+index] }': [*range(93,99),*range(100,107)],
    '      celadon = {"125"=>276, "126"=>277, "127"=>278, "128"=>279}': [125,126,127,128],
}

def render_gate(source, expected, *, qa=True):
    need(len(expected)==len(set(expected.values()))==182,"need exact whole-lab registry")
    def ruby_map(keys):
        return "{"+", ".join(f'"{i}"=>{expected[i]}' for i in sorted(keys))+"}"
    for needle,keys in LEGACY_LINES.items():
        need(source.count(needle)==1,"RegionStart legacy guard changed")
        name=needle.split(" = ",1)[0]
        source=source.replace(needle,name+" = "+ruby_map(keys),1)
    loc='    return nil unless rest.empty? && pairs.length == expected_count\n'
    i=source.index('  def self.kanto_compact_maps(spawn)')
    need(source[i:].count(loc)==1,"cannot bind exact remapped registry to the scoped Kanto gate")
    checks=loc+'''    return nil unless ENV["BLUE_MAPID_KR04D_NONCE"].to_s.match?(/\\A[0-9a-f]{24}\\z/) && raw.match?(/"lab_only"\\s*:\\s*true/) && expected_count == 182
    return nil unless pairs.to_h.transform_values(&:to_i) == '''+ruby_map(expected)+'\n'
    if not qa:
        checks=loc+'''    return nil unless raw.match?(/"lab_only"\s*:\s*true/) && expected_count == 182
    return nil unless raw.match?(/"mapid_runtime"\s*:\s*"BlueMapIDLabWindows-v1"/)
    return nil unless pairs.to_h.transform_values(&:to_i) == '''+ruby_map(expected)+'\n'
        return source[:i]+source[i:].replace(loc,checks,1), {}
    source=source[:i]+source[i:].replace(loc,checks,1)
    j=source.index("\n  def self.kanto_integrated?",i)
    gate=source[i:j].splitlines(keepends=True)
    labels={n:line.strip() for n,line in enumerate(gate) if "return nil" in line}
    for n in labels:
        old=gate[n]
        probe=f'(File.binwrite("Data/blue-mapid-kr04d-gate.txt", "{n}"); return nil)'
        gate[n]=old.replace("return nil",probe,1)
    tagged=source[:i]+"".join(gate)+source[j:]
    return tagged, labels

def inject(raw):
    obj=Marshal(raw);rows=obj.read()
    main=[r for r in rows if r[1]==b"Main"]
    need(obj.i==len(raw) and len(main)==1,"unexpected scripts archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    point="    Game.set_up_system"
    need(script.count(point)==1,"cannot inject scoped fixture after native compiler")
    calls='\n'.join(f'      load "Data/{f}"' for f in FILES)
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
      KantoK06CeladonNativeCheck.run
      ids = [125,126,127,128].map { |sid| BlueKantoPilot.kanto_map_id(sid) }
      raise "wrong Celadon runtime indices" unless ids == [598,599,74,75]
      File.binwrite("Data/blue-mapid-kr04d-native.txt", "#{nonce},'''+MARKER+''',598,599,74,75")
      puts "'''+MARKER+'''"
    rescue Exception => error
      File.write("Data/blue-mapid-kr04d-native-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(point,body+point).encode("utf8")))
    return b"\x04\x08"+dump(rows)

def run(game,prior,mesa,receipt):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    game=game.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==
         "refs/heads/feature/mapid-blocos-regionais" and game==(ROOT/".blue-work/kanto-mapid-reindexed-182").resolve()
         and receipt.resolve().parent==runner and not receipt.exists(),"invalid Lab runtime root")
    st=json.loads(prior.read_text(encoding="utf8"))
    need(st["marker"]==STRUCTURE and st["total_candidate_maps"]==182,"missing isolated K06 structure receipt")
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
        target.write_bytes((ROOT/"scripts/regions"/f).read_bytes())
    scripts=game/"Data/Scripts.rxdata"; scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p=mesa/"x64"/f
        if p.is_file():
            shutil.copy2(p,game/f)
    need((game/"opengl32.dll").is_file(),"missing verified Mesa")
    profile=runner/"blue-mapid-kr04d-profile";profile.mkdir()
    for p in ("appdata","local","home"):
        (profile/p).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
        BLUE_MAPID_KR04D_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    proof=game/"Data/blue-mapid-kr04d-native.txt"
    official=game/"Data/blue-kanto-k06-celadon-native-proof.txt"
    error=game/"Data/blue-mapid-kr04d-native-error.txt"
    trace=game/"Data/blue-kanto-k06-celadon-trace.txt"
    need(not any(x.exists() for x in (proof,official,error,trace)),"stale proof")
    for i in (1,2):
        log=profile/f"game-{i}.log"
        with log.open("xb") as f:
            proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            try:
                status=proc.wait(timeout=180)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();status="timeout"
        tail=log.read_text(encoding="utf8",errors="replace")[-6000:]
        if error.exists():
            detail=error.read_text(encoding="utf8",errors="replace")[-9000:]
            gate=game/"Data/blue-mapid-kr04d-gate.txt"
            if gate.is_file():
                mark=int(gate.read_text(encoding="ascii"))
                detail+="\nExact readiness condition: "+labels.get(mark,"unknown guard")
            raise RuntimeError(detail)
        if proof.exists():
            need(status==0 and official.is_file() and proof.read_text(encoding="ascii")==
                 f"{nonce},{MARKER},598,599,74,75","native Celadon receipt mismatch")
            break
        if i==2 or status!=0:
            raise RuntimeError(f"no Celadon native receipt ({status})\n"+tail+
                 (trace.read_text(encoding="utf8",errors="replace")[-4000:] if trace.exists() else ""))
    need((game/"Data/PluginScripts.rxdata").is_file() and not (game/"Data/blue-compile-request.txt").exists(),
         "native compiler marker remains pending")
    receipt.write_text(json.dumps({"marker":MARKER,"scope":"isolated entire 182 compiled; native Celadon services only",
         "new_maps":[598,599,74,75],"proof":official.read_text(encoding="utf8")},indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(MARKER)

if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
