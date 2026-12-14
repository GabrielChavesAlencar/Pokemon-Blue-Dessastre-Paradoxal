"""Prove the real N loss/rematch, two-way gate and reward on the approved Route 2 art."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from audit_unova_route2_next_batch import audit
from run_unova_approved_opening_batch import native, packed
from mount_unova_r01_v5 import need
from stage import serialize

HERE=Path(__file__).parent
def replace(text,a,b):
    need(text.count(a)==1,"Historical QA witness drifted: "+repr(a[:70]))
    return text.replace(a,b,1)

def main_code(callbacks,story):
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    split=field.index("  def self.run(config)")
    helper=field[:split]+"end\n"
    # The generic walk probe avoids every event cell. Route 2 intentionally
    # puts the shoes trigger in the only lane, so allow only this verified,
    # completed touch event through planning. Native passability still applies.
    helper=replace(helper,
        '    blocked = $game_map.events.values.map { |event| [event.x, event.y] } - [target]',
        '''    blocked = $game_map.events.values.map { |event| [event.x, event.y] } - [target]
    if $game_map.map_id==4047 && BlueUnovaBiancaScene.progress &&
       BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE]
      shoes=$game_map.events.fetch(2)
      require!(shoes.trigger==1 && [shoes.x,shoes.y]==[22,40],"Wrong completed shoes trigger")
      blocked.delete([shoes.x,shoes.y])
    end''')
    helper=replace(helper,
        '      require!(System.uptime < deadline, "Movimento não terminou")\n    end\n  end',
        '''      require!(System.uptime < deadline, "Movimento não terminou")
    end
    if position==[4047,22,40] && BlueUnovaBiancaScene.progress &&
       BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE]
      shoes=$game_map.events.fetch(2)
      finish_interaction(shoes.id) if shoes.starting
      require!($player.has_running_shoes && BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE],
               "Crossing the completed trigger lost the reward")
    end
  end''')
    test=(HERE/"un02_route2_native.rb").read_text("utf-8")
    for a,b in (
        ('a.name=="N Accumula BW1 QA"','a.name=="N BW1 QA"'),
        ("path_to([20,15])","path_to([16,16])"),
        ("position==[4005,15,0]","position==[4005,0,11]"),
        ("infos.size==216","infos.size==215"),
        ("edges.size==16","edges.size==14"),
        ("$data_system.start_x=24","$data_system.start_x=29"),
        ("$data_system.start_y=9","$data_system.start_y=18"),
        ("position==[4005,24,9]","position==[4005,29,18]"),
        ("position==[4005,20,15]","position==[4005,16,16]"),
        ('position==[4047,18,32] && $game_map.width==32 && $game_map.height==34 &&\n             $game_map.events.size==1',
         'position==[4047,23,40] && $game_map.width==64 && $game_map.height==64 &&\n             $game_map.events.size==3'),
        ("travel=path_to([12,1])","travel=path_to([51,1])"),
        ("position==[4047,12,1] && !$game_player.passable?(12,1,8)","position==[4047,51,1] && !$game_player.passable?(51,1,8)"),
        ("position==[4005,15,1]","position==[4005,1,11]"),
    ):
        test=replace(test,a,b)
    test=replace(test,"    $game_system.encounter_disabled=true",
        "    $game_system.encounter_disabled=true\n    $player.has_running_shoes=false")
    n="    receipts=[cross(scene,go)]"
    reward=n+"""
    require!(!$player.has_running_shoes && !BlueUnovaBiancaScene.progress.key?(BlueUnovaRoute2Shoes::DONE),
             "Reward already planted in the scratch fixture")
    BlueUnovaBiancaScene.progress[BlueUnovaMomXtransceiver::DONE]=true
    # Seed only the previous phone call; the shoes event must execute through map touch.
    shoes=$game_map.events.fetch(2)
    def BlueUnovaRoute2Shoes.pbMessage(_line); end
    path_to([22,40]).each { |d| step(d) }
    require!(shoes.starting,"Walking did not start the shoes event")
    finish_interaction(shoes.id)
    require!($player.has_running_shoes && BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE],
             "Shoes were not granted")
    require!(!BlueUnovaRoute2Shoes.play,"Shoes can be granted twice")
    path_to([23,40]).each { |d| step(d) }
    scene.dispose
    scene=nil
    require!(reload_here==[4047,23,40] && $player.has_running_shoes &&
             BlueUnovaBiancaScene.progress[BlueUnovaFirstN::DONE] &&
             BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE],"Route 2 reopen lost events")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.update
    native_sets=scene.instance_variable_get(:@spritesets)
    require!(native_sets.respond_to?(:values),"Missing scene spritesets")
    ss=native_sets.values.find { |entry| entry.instance_variable_get(:@unova_route2_qa_chunks) }
    pages=ss && ss.instance_variable_get(:@unova_route2_qa_chunks)
    require!(pages && pages.length==16 && pages.all? { |sp,_,_| !sp.disposed? && sp.bitmap },
             "The approved Route 2 raster pages did not mount")
    """
    test=replace(test,n,reward)
    test=replace(test,'rows=receipts.map','require!(Dir.children(saves).any? { |x| x.start_with?("File A.") },"Missing disposable save")\n    rows=receipts.map')
    test=replace(test,'[ENV.fetch("BLUE_MAPID_NONCE"),"N:2,1|"+proof]','[ENV.fetch("BLUE_MAPID_NONCE"),"N:2,1|"+proof,"ROUTE2_V2_SHOES_RELOAD_AND_16_PAGES_OK"]')
    checks=("Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)\n",
            "Spriteset_Map.prepend(UnovaApprovedRoute2RasterQA)\n")
    for x in checks: callbacks=replace(callbacks,x,"")
    marker="  PluginManager.runPlugins\n"
    test=replace(test,marker,marker+"  "+checks[0]+"  "+checks[1])
    return (callbacks+"\n"+helper+"\n"+story+"\n"+test).encode("utf-8")

def run(stock,mesa,receipt,archive):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
        os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
        stock==runner/"blue-mapid-donor" and receipt.parent.resolve()==runner and not receipt.exists(),
        "Only disposable Unova Windows QA")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==native.DONOR,
         "Unexpected pinned donor")
    original={p:sha256(p.read_bytes()).hexdigest() for p in (stock/"Data").glob("Map*.rxdata")
              if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}
    need(len(original)==207,"Unexpected stock map count")
    work=runner/"blue-unova-route2-v2-work"
    audit(stock,work,archive)
    road=work/"road"
    overlay=road/"opening-overlay"
    a=json.loads((road/"seven-receipt.json").read_bytes())
    edges=[{"source":s,"event":e,"threshold":[x,y],"destination":d,"arrival":[u,v]} for s,e,x,y,d,u,v in a["links"]]
    edges.extend([{"source":4005,"event":3,"threshold":[0,11],"destination":4047,"arrival":[23,40]},
                  {"source":4047,"event":1,"threshold":[24,40],"destination":4005,"arrival":[1,11]}])
    need(len(edges)==14 and len({(r["source"],r["destination"]) for r in edges})==14,"Edge contract changed")
    base=road/"route-baseline/pilot/Graphics/Tilesets"/(native.NAME+".png")
    graphic=stock/"Graphics/Tilesets"/base.name
    need(not graphic.exists(),"Would overwrite donor pilot atlas")
    shutil.copyfile(base,graphic)
    installed={}
    for f in overlay.rglob("*"):
        if not f.is_file(): continue
        rel=f.relative_to(overlay).as_posix()
        if rel=="Data/Scripts.rxdata": continue
        out=stock/rel
        raw=f.read_bytes()
        if rel.startswith("Graphics/Characters/"):
            need(out.is_file() and out.read_bytes()==raw,"A QA sprite would overwrite original art")
            continue
        need(rel in native.CONTROL or not out.exists(),"Would overwrite donor file: "+rel)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        installed[rel]=raw
    (stock/"Data/blue-mapid-un02-native-config.dat").write_bytes(serialize(packed({"edges":edges})))
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=mesa/"x64"/name
        if src.is_file(): shutil.copy2(src,stock/name)
    need((stock/"opengl32.dll").is_file(),"Verified Mesa missing")
    profile=runner/"blue-unova-route2-profile"
    profile.mkdir()
    for n in ("appdata","localappdata","saves"): (profile/n).mkdir()
    script=stock/"Data/Scripts.rxdata"
    script.write_bytes(native.patch(script.read_bytes(),main_code((road/"route2-qa-source.rb").read_text("utf-8"),
        (road/"route-baseline/pilot/Data/blue-mapid-ur03-story.rb").read_text("utf-8"))))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
               LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    with (profile/"native.log").open("xb") as log:
        rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,stdout=log,
                          stderr=subprocess.STDOUT,timeout=300,check=False).returncode
    witness=profile/"route2-native.txt"
    if rc!=0 or not witness.is_file():
        stage=profile/"stage.txt"
        raise RuntimeError("Route 2 Windows QA failed: "+(stage.read_text("utf-8",errors="replace") if stage.is_file() else str(rc)))
    values=witness.read_text(encoding="utf-8").splitlines()
    need(len(values)==5 and values[0]==nonce and values[1].startswith("N:2,1|") and
         values[2]=="ROUTE2_V2_SHOES_RELOAD_AND_16_PAGES_OK" and
         values[3].startswith("4005,4047,23,40,") and values[4].startswith("4047,4005,1,11,"),
         "Incomplete native Route 2 witness")
    need(all(sha256(p.read_bytes()).hexdigest()==v for p,v in original.items()) and
         all((stock/rel).read_bytes()==raw for rel,raw in installed.items()),"Stock or candidate inputs changed")
    receipt.write_text(json.dumps({"marker":"UNOVA_ROUTE2_V2_NATIVE_WIN_GATE_SHOES_SAVE_OK",
        "verified_n_decisions":[2,1],"native_route":4047,"north_closed":True,
        "native_evidence":values[1:],"campaign_changed":False,"user_saves_used":False},indent=2)+"\n",
        encoding="utf-8")
    print("UNOVA_ROUTE2_V2_NATIVE_WIN_GATE_SHOES_SAVE_OK")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--probe-preflight",type=Path)
    for n in ("stock","archive","mesa","receipt"): p.add_argument("--"+n,type=Path)
    a=p.parse_args()
    if a.probe_preflight:
        road=a.probe_preflight
        target=road/"route2-v2-native-main.rb"
        target.write_bytes(main_code((road/"route2-qa-source.rb").read_text("utf-8"),
             (road/"route-baseline/pilot/Data/blue-mapid-ur03-story.rb").read_text("utf-8")))
        subprocess.run(["ruby","-c",str(target)],check=True)
    else:
        need(all((a.stock,a.mesa,a.receipt,a.archive)),"Incomplete Windows QA paths")
        run(a.stock,a.mesa,a.receipt,a.archive)
