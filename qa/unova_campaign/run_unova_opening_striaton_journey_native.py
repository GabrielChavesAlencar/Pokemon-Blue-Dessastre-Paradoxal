"""One-profile QA: Nuvema to Striaton with real N and Bianca victories."""
import argparse
import json
from pathlib import Path
import subprocess

from mount_unova_r01_v5 import need
from run_unova_route2_striaton_seam_native import run, main_code, payload

HERE=Path(__file__).parent
MARKER="UNOVA_APPROVED_OPENING_STRIATON_REAL_GATE_OK"

def build(work):
    road=work/"route/road"
    report=json.loads((road/"seven-receipt.json").read_bytes())
    rows={(s,d):(s,e,[x,y],d,[u,v]) for s,e,x,y,d,u,v in report["links"]}
    sequence=((4002,4004),(4004,4005),(4005,4004),(4004,4002))
    need(len(rows)==12 and all(p in rows for p in sequence),"Nuvema and Accumula original doors drifted")
    code=main_code(work).decode("utf-8")
    pivot="# Exercise the approved Route 2 V2 / Striaton seam"
    need(code.count(pivot)==1,"Unexpected seam probe")
    code=code.split(pivot)[0]
    where=code.index("    require!($game_map.map_id == source")
    need(where>0,"Unexpected native fieldwork helpers")
    needle='    blocked = $game_map.events.values.map { |event| [event.x, event.y] } - [target]'
    need(code.count(needle)==1,"Unexpected navigation helper")
    code=code.replace(needle,needle+'''
    if $game_map.map_id==4047 && BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE]
      require!($game_map.events.fetch(2).trigger==1,"Wrong shoes touch event")
      blocked.delete([22,40])
    end''')
    needle='      require!(System.uptime < deadline, "Movimento não terminou")\n    end\n  end'
    need(code.count(needle)==1,"Unexpected step helper")
    code=code.replace(needle,needle[:-6]+'''
    if position==[4047,22,40] && BlueUnovaBiancaScene.progress[BlueUnovaRoute2Shoes::DONE]
      finish_interaction(2) if $game_map.events.fetch(2).starting
    end
  end''')
    # Use the verified portable coordinate beside Nuvema's Route 1 exit,
    # without moving any event, portal, or shared map entry.
    start=rows[(4004,4002)][4]
    data=[start,[rows[p] for p in sequence]]
    return (code+"\nBLUE_UNOVA_OPENING_CONFIG="+json.dumps(data)+"\n"+
            (HERE/"unova_approved_opening_striaton_native_probe.rb").read_text("utf-8")).encode("utf-8")

def verify(lines,nonce):
    want=[(4002,4004),(4004,4005),(4005,4047),(4047,4066),(4066,4067),
          (4067,4066),(4066,4047),(4047,4005),(4005,4004),(4004,4002)]
    need(lines[:4]==[nonce,MARKER,"N:2,1;Bianca:2,1","deny:3;reopen:1"] and len(lines)==4+len(want),
         "Missing battles, guards, save, or journey witness")
    actual=[tuple(map(int,line.split(","))) for line in lines[4:]]
    need([(a,b) for a,b,*_ in actual]==want and all(row[-1]>0 for row in actual),
         "Wrong route order or movement")
    return {"marker":MARKER,"transfers":actual,"verified_denials":3,"save_reopens":1,
            "antecedent_victories_seeded":False,"seeded_setup":["starter identity","prior phone call","prior Plaza speech"],
            "campaign_changed":False,"user_saves_used":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("stock","mesa","receipt","archive","probe-preflight"):
        p.add_argument("--"+key,type=Path)
    a=p.parse_args()
    if a.probe_preflight:
        payload(a.probe_preflight)
        rb=a.probe_preflight/"opening-striaton.rb"
        rb.write_bytes(build(a.probe_preflight))
        subprocess.run(["ruby","-c",str(rb)],check=True)
        print("UNOVA_APPROVED_OPENING_STRIATON_PREFLIGHT_OK")
    else:
        run(a.stock,a.mesa,a.receipt,a.archive,build_main=build,verify=verify)
