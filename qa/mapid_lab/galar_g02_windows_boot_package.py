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

def plan(world,arm,out):
    runner=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    guard(os.getenv("GITHUB_ACTIONS")=="true" and all(r.resolve().parent==runner and not r.is_symlink() for r in (world,arm,out)) and
      not out.exists(),"new hosted scratch only")
    w=(world/"receipt.json").read_bytes(); a=(arm/"receipt.json").read_bytes()
    world_index,arm_index=json.loads(w),json.loads(a)
    guard(not any(world_index[k] for k in ("native","installer","mounted","launcher_linked")) and
      not any(arm_index[k] for k in ("armed","native","installer")) and arm_index["world_sha256"]==digest(w),
      "only untouched signed world")
    resources={p:exact(world,p,h) for p,h in world_index["files"].items()}
    guards={p:exact(arm,p,h,100000) for p,h in arm_index["source_pins"].items()}
    guard(len([p for p in resources if p.startswith("Data/Map") and p[8:12].isdigit()])==12 and
      set(guards)=={"Campaign.route2-qa.rb","GalarFirstRailJourney.rb","GalarRoute2AfterBattle.rb",
                   "GalarRoute2HopCheckpoint.rb","GalarRoute2Session.rb","GalarRoute2Story.rb"} and
      "Runtime/Journey.rb" in resources,"wrong exact phase inputs")
    engine=resources["Runtime/GalarRailEngineEnvelope.rb"]
    bridge=(ROOT/PORT).read_bytes()
    host=(ROOT/LOADER).read_bytes()
    guard(len(bridge)<25000 and len(host)<25000 and b"module BlueGalarWindowsOpening" in host,
          "unexpected scope of executable host")
    bootstrap={
       "world":digest(w),"activation":digest(a),"bridge":digest(bridge),
       "engine":digest(engine),"loader":digest(host),"candidate_maps":12,"windows_executable_launched":False,
       "campaign_plugin_source_sha256":digest(guards["Campaign.route2-qa.rb"]),
       "journey_plugin_source_sha256":digest(resources["Runtime/Journey.rb"]),
       "mode":"g02_exact_bundle","installer":False,"save_files":0}
    launcher="""# Generated for the hosted runner's disposable candidate only.
raise 'not hosted Windows Galar QA' unless ENV['GITHUB_ACTIONS']=='true' &&
  ENV['RUNNER_OS']=='Windows' && ENV['BLUE_GALAR_L_MODE']=='g02_exact_bundle'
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
begin
  raise 'isolated combined Galar boot refused' unless BlueGalarWindowsOpening.boot!(game:root,
    profile:profile,nonce:ENV.fetch('BLUE_GALAR_L_NONCE'),edition:{'sword'=>:sword,'shield'=>:shield}.fetch(ENV.fetch('BLUE_GALAR_EDITION')),
    world_pin:'@WORLD@',activation_pin:'@ARM@',bridge_pin:'@BRIDGE@')
  ready=BlueRegionStart.galar_spawn
  raise 'wrong candidate title spawn' unless ready==[7021,7,7] && Dir.empty?(saves)
  File.open(File.join(profile,'g02-booted.json'),'xb'){|f|
    f.write(BlueGalarRailEngineEnvelope.generate({'schema'=>'galar-g02-windows-boot-smoke-v1',
      'nonce'=>ENV.fetch('BLUE_GALAR_L_NONCE'),'spawn'=>ready,'saves'=>0,'gameplay'=>false,'installer'=>false})+"\\n")
  }
ensure
  SaveData.send(:remove_const,:SAVE_DIR)
  SaveData.const_set(:SAVE_DIR,old)
end
"""
    for marker,key in (("@HOST@","loader"),("@WORLD@","world"),("@ARM@","activation"),("@BRIDGE@","bridge")):
        launcher=launcher.replace(marker,bootstrap[key])
    launcher=launcher.encode("utf-8")
    bootstrap["launch_entry"]=digest(launcher)
    out.mkdir()
    for rel,body in {**resources,**{"Activation/"+k:v for k,v in guards.items()},
       "receipt.json":w,"Activation/receipt.json":a,"Activation/GalarRoute2RailBridge.rb":bridge,
       "Activation/GalarWindowsOpening.rb":host,"Activation/launch-entry.rb":launcher}.items():
        f=out/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as fd:fd.write(body)
    (out/"windows-bootstrap-plan.json").write_text(json.dumps(bootstrap,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_WINDOWS_BOOT_INPUTS_OK maps=12 campaign_plugin=1 journey_plugin=1 native=false saves=0")

if __name__=="__main__":plan(*map(Path,sys.argv[1:]))
