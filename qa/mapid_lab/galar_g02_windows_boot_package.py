"""Package the signed boot inputs for a single runner; do not start or release."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys

ROOT=Path(__file__).resolve().parents[2]
PORT="scripts/regions/GalarRoute2RailBridge.rb"
LOADER="qa/mapid_lab/galar_g02_windows_opening_host.rb"

def digest(raw):return sha256(raw).hexdigest()
def guard(ok,msg):
    if not ok:raise ValueError(msg)
def exact(dir_,p,h,limit=16*1024*1024):
    q=dir_/p
    guard(not p.startswith("/") and "\\" not in p and ":" not in p and ".." not in Path(p).parts and
          q.is_file() and not q.is_symlink() and q.resolve().is_relative_to(dir_.resolve()) and
          0<q.stat().st_size<=limit,"unexpected cohort input "+p)
    raw=q.read_bytes()
    guard(digest(raw)==h,"cohort bytes changed "+p)
    return raw

def plan(world,arm,out,motostoke=None):
    runner=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    guard(os.getenv("GITHUB_ACTIONS")=="true" and all(r.resolve().parent==runner and not r.is_symlink() for r in (world,arm,out,*((motostoke,) if motostoke else ()))) and
      not out.exists(),"new hosted scratch only")
    w=(world/"receipt.json").read_bytes(); a=(arm/"receipt.json").read_bytes()
    world_index,arm_index=json.loads(w),json.loads(a)
    guard(not any(world_index[k] for k in ("native","installer","mounted","launcher_linked")) and
      not any(arm_index[k] for k in ("armed","native","installer")) and arm_index["world_sha256"]==digest(w),
      "only untouched signed world")
    resources={p:exact(world,p,h) for p,h in world_index["files"].items()}
    guards={p:exact(arm,p,h,100000) for p,h in arm_index["source_pins"].items()}
    count=18 if motostoke else 12
    mode="g02_motostoke_exact_bundle" if motostoke else "g02_exact_bundle"
    guard(len([p for p in resources if p.startswith("Data/Map") and p[8:12].isdigit()])==count and
      set(guards)=={"Campaign.route2-qa.rb","GalarFirstRailJourney.rb","GalarRoute2AfterBattle.rb",
                   "GalarRoute2HopCheckpoint.rb","GalarRoute2Session.rb","GalarRoute2Story.rb"} and
      "Runtime/Journey.rb" in resources,"wrong exact phase inputs")
    engine=resources["Runtime/GalarRailEngineEnvelope.rb"]
    bridge=(ROOT/PORT).read_bytes()
    host=(ROOT/LOADER).read_bytes()
    guard(len(bridge)<25000 and len(host)<25000 and b"module BlueGalarWindowsOpening" in host,
          "unexpected scope of executable host")
    extra={}
    packet_pin=None
    if motostoke:
        packet=(motostoke/"host-packet.json").read_bytes()
        row=json.loads(packet)
        guard(row.get("schema")=="galar-g02-motostoke-windows-source-packet-v1" and
          [row[k] for k in ("world","rail_activation","map_count","game_opened","installed","installer","save_files")]
          ==[digest(w),digest(a),18,False,False,False,0] and world_index["rekeyed_motostoke"],
          "not the exact Motostoke host packet")
        mod=exact(motostoke,"receipt.json",row["motostoke_activation"],24000)
        controller=json.loads(mod)
        wanted={"GalarNativeActionTransit.rb","GalarSouthTrail.rb","GalarMeetupGift.rb","GalarMotostokeCityBridge.rb",
          "GalarMotostokeFirstVisit.rb","GalarMotostokeLift.rb","GalarMotostokeEntry.rb","GalarBudewFirstNight.rb",
          "GalarMotostokeCeremony.rb","GalarMotostokeArenaGate.rb","GalarCeremonyTransitBinding.rb",
          "GalarMotostokeHopOpponent.rb","GalarSouthernCampaignBinding.rb"}
        guard(controller["revision"]==digest(w) and set(controller["activation_sources"])==wanted,
          "unexpected southern loader dependency closure")
        extra={"Activation/Motostoke/"+n:exact(motostoke,n,h,100000) for n,h in controller["activation_sources"].items()}
        extra["Activation/Motostoke/GalarMotostokeActivation.rb"]=exact(motostoke,"GalarMotostokeActivation.rb",
          row["motostoke_loader"],100000)
        extra["Activation/Motostoke/receipt.json"]=mod
        extra["Activation/Motostoke/host-packet.json"]=packet
        packet_pin=digest(packet)
    bootstrap={
       "world":digest(w),"activation":digest(a),"bridge":digest(bridge),
       "engine":digest(engine),"loader":digest(host),"candidate_maps":count,"motostoke_packet_sha256":packet_pin,"windows_executable_launched":False,
       "campaign_plugin_source_sha256":digest(guards["Campaign.route2-qa.rb"]),
       "journey_plugin_source_sha256":digest(resources["Runtime/Journey.rb"]),
       "mode":mode,"installer":False,"save_files":0}
    launcher="""# Generated for the hosted runner's disposable candidate only.
raise 'not hosted Windows Galar QA' unless ENV['GITHUB_ACTIONS']=='true' &&
  ENV['RUNNER_OS']=='Windows' && ENV['BLUE_GALAR_L_MODE']=='@MODE@'
root=File.realpath(Dir.pwd)
runner=File.realpath(ENV.fetch('RUNNER_TEMP'))
profile=File.realpath(ENV.fetch('BLUE_GALAR_L_PROFILE'))
paths=[root,profile]
raise 'profile outside hosted scratch' unless paths.all?{|p|p.downcase.start_with?(runner.downcase+File::SEPARATOR)} &&
  !root.casecmp?(profile) && ENV.fetch('BLUE_GALAR_L_NONCE').match?(/\\A[0-9a-f]{24}\\z/)
saves=File.join(profile,'saves')
raise 'nonempty launch scratch save path' unless File.directory?(saves) && !File.symlink?(saves) &&
  File.dirname(File.realpath(saves)).casecmp?(profile) && Dir.empty?(saves)
[:APPDATA,:LOCALAPPDATA,:USERPROFILE,:HOME].zip(%w[appdata local home home]).each do |name,dir|
  dst=File.join(profile,dir)
  raise 'unsandboxed game profile' unless File.directory?(dst) && !File.symlink?(dst) &&
    File.realpath(ENV.fetch(name.to_s)).casecmp?(File.realpath(dst))
end
load 'Runtime/GalarRailEngineEnvelope.rb'
src=File.binread('Activation/GalarWindowsOpening.rb',100001)
raise 'wrong scratch host digest' unless src.bytesize.between?(1,100000) &&
  BlueGalarRailEngineEnvelope.sha256(src)=='@HOST@'
eval(src,TOPLEVEL_BINDING,'GalarWindowsOpening.rb',1)
old=SaveData::SAVE_DIR
SaveData.send(:remove_const,:SAVE_DIR)
SaveData.const_set(:SAVE_DIR,saves.freeze)
keep_isolated_save_path=false
begin
  raise 'isolated combined Galar boot refused' unless BlueGalarWindowsOpening.boot!(game:root,
    profile:profile,nonce:ENV.fetch('BLUE_GALAR_L_NONCE'),edition:{'sword'=>:sword,'shield'=>:shield}.fetch(ENV.fetch('BLUE_GALAR_EDITION')),
    world_pin:'@WORLD@',activation_pin:'@ARM@',bridge_pin:'@BRIDGE@',motostoke_plan_pin:@MOTOSTOKE@)
  ready=BlueRegionStart.galar_spawn
  raise 'wrong candidate title spawn' unless ready==[7021,7,7] && Dir.empty?(saves)
  File.open(File.join(profile,'g02-booted.json'),'xb'){|f|
    f.write(BlueGalarRailEngineEnvelope.generate({'schema'=>'galar-g02-windows-boot-smoke-v1',
      'nonce'=>ENV.fetch('BLUE_GALAR_L_NONCE'),'spawn'=>ready,'saves'=>0,'gameplay'=>false,'installer'=>false})+"\\n")
  }
  # Keep the dedicated save path for all 18-map observers, not just boot.
  keep_isolated_save_path=ENV['BLUE_GALAR_L_MODE']=='g02_motostoke_exact_bundle'
ensure
  unless keep_isolated_save_path
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,old)
  end
end
"""
    for marker,key in (("@HOST@","loader"),("@WORLD@","world"),("@ARM@","activation"),("@BRIDGE@","bridge")):
        launcher=launcher.replace(marker,bootstrap[key])
    launcher=launcher.replace('@MODE@',mode).replace('@MOTOSTOKE@',repr(packet_pin) if packet_pin else 'nil')
    launcher=launcher.encode("utf-8")
    bootstrap["launch_entry"]=digest(launcher)
    out.mkdir()
    for rel,body in {**resources,**{"Activation/"+k:v for k,v in guards.items()},
       **extra,"receipt.json":w,"Activation/receipt.json":a,"Activation/GalarRoute2RailBridge.rb":bridge,
       "Activation/GalarWindowsOpening.rb":host,"Activation/launch-entry.rb":launcher}.items():
        f=out/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as fd:fd.write(body)
    (out/"windows-bootstrap-plan.json").write_text(json.dumps(bootstrap,sort_keys=True)+"\n",encoding="utf-8")
    print(f"MAPID_GALAR_G02_WINDOWS_BOOT_INPUTS_OK maps={count} campaign_plugin=1 journey_plugin=1 native=false saves=0")

if __name__=="__main__":plan(*map(Path,sys.argv[1:]))
