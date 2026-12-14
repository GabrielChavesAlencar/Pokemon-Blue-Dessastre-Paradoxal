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

def plan(world,arm,out,motostoke=None,wild=None,first_mine=None):
    runner=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    paths=[p for p in (world,arm,out,motostoke,wild,first_mine) if p is not None]
    guard(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==runner and not p.is_symlink() for p in paths) and
      not out.exists(),"new hosted scratch only")
    w=(world/"receipt.json").read_bytes(); a=(arm/"receipt.json").read_bytes()
    world_index,arm_index=json.loads(w),json.loads(a)
    guard(not any(world_index[k] for k in ("native","installer","mounted","launcher_linked")) and
      not any(arm_index[k] for k in ("armed","native","installer")) and arm_index["world_sha256"]==digest(w),
      "only untouched signed world")
    resources={p:exact(world,p,h) for p,h in world_index["files"].items()}
    guards={p:exact(arm,p,h,100000) for p,h in arm_index["source_pins"].items()}
    count=22 if first_mine else 18 if motostoke else 12
    mode="g03_mine_exact_bundle" if first_mine else "g02_motostoke_exact_bundle" if motostoke else "g02_exact_bundle"
    guard(not first_mine or (motostoke and wild and world_index.get("rekeyed_first_mine") is True),
       "cannot publish Mine packet without the scoped completed inputs")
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
          ==[digest(w),digest(a),count,False,False,False,0] and world_index["rekeyed_motostoke"],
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
    wild_pin=None
    if wild:
        guard(motostoke is not None,"wild program must extend the sealed 18-map world")
        raw=(wild/"receipt.json").read_bytes()
        guard(0<len(raw)<=24000,"invalid wild receipt")
        proof=json.loads(raw)
        guard([proof[k] for k in ("map","revision","map_sha256","native","armed","field_methods_active")]==
          [7012,digest(w),world_index["files"]["Data/Map7012.rxdata"],False,False,False] and
          proof["effective_ground_grass"]==len(proof["grass"])==95,"wrong Route 2 step program")
        prefix="Activation/Route2Wild/"
        extra[prefix+"receipt.json"]=raw
        for fname,key in (("GalarRoute2WildSource.rb","script_sha256"),("GalarRoute2HiddenEncounters.rb","hidden_loader_sha256")):
            extra[prefix+fname]=exact(wild,fname,proof[key],100000)
        wild_pin=digest(raw)
    mine_pin=mine_loader=None
    if first_mine:
        mp=(first_mine/"receipt.json").read_bytes()
        guard(0<len(mp)<=24000,"invalid first Mine activation receipt")
        signed=json.loads(mp)
        wanted={"GalarFirstMineNative.rb","GalarFirstMineStory.rb","GalarFirstMineBedeOpponent.rb",
                "GalarFirstMineCampaignBinding.rb","GalarMineReusableRope.rb","GalarRoute3Optionals.rb","GalarRoute3Trainers.rb","GalarRoute3WildSource.rb"}
        guard(signed["schema"]=="galar-g03-first-mine-activation-source-v1" and
          [signed[k] for k in ("world","native","installer","armed","doors")]==[digest(w),False,False,False,8] and
          set(signed["source_pins"])==wanted,"wrong first Mine activation cohort")
        prefix="Activation/FirstMine/"
        extra[prefix+"receipt.json"]=mp
        for name,h in signed["source_pins"].items():extra[prefix+name]=exact(first_mine,name,h,100000)
        loader=(ROOT/"scripts/regions/GalarFirstMineActivation.rb").read_bytes()
        guard(0<len(loader)<100000 and b"module BlueGalarFirstMineActivation" in loader,"wrong Mine loader source")
        extra[prefix+"GalarFirstMineActivation.rb"]=loader
        mine_pin,mine_loader=digest(mp),digest(loader)
    bootstrap={
       "world":digest(w),"activation":digest(a),"bridge":digest(bridge),
       "engine":digest(engine),"loader":digest(host),"candidate_maps":count,"motostoke_packet_sha256":packet_pin,"route2_hidden_sha256":wild_pin,"first_mine_sha256":mine_pin,"first_mine_loader_sha256":mine_loader,"windows_executable_launched":False,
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
    world_pin:'@WORLD@',activation_pin:'@ARM@',bridge_pin:'@BRIDGE@',motostoke_plan_pin:@MOTOSTOKE@,route2_wild_pin:@R02WILD@,first_mine_pin:@MINE@,first_mine_loader_pin:@MINELOADER@)
  ready=BlueRegionStart.galar_spawn
  raise 'wrong candidate title spawn' unless ready==[7021,7,7] && Dir.empty?(saves)
  File.open(File.join(profile,'g02-booted.json'),'xb'){|f|
    f.write(BlueGalarRailEngineEnvelope.generate({'schema'=>'galar-g02-windows-boot-smoke-v1',
      'nonce'=>ENV.fetch('BLUE_GALAR_L_NONCE'),'spawn'=>ready,'saves'=>0,'gameplay'=>false,'installer'=>false})+"\\n")
  }
  # Keep the dedicated save path for all 18-map observers, not just boot.
  keep_isolated_save_path=%w[g02_motostoke_exact_bundle g03_mine_exact_bundle].include?(ENV['BLUE_GALAR_L_MODE'])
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
    launcher=launcher.replace('@R02WILD@',repr(wild_pin) if wild_pin else 'nil')
    launcher=launcher.replace('@MINE@',repr(mine_pin) if mine_pin else 'nil')
    launcher=launcher.replace('@MINELOADER@',repr(mine_loader) if mine_loader else 'nil')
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
    if wild_pin:print("MAPID_GALAR_G02_ROUTE2_HIDDEN_WINDOWS_SOURCE_READY grass=95 rate=essentials_land native=false")

if __name__=="__main__":plan(*map(Path,sys.argv[1:]))
