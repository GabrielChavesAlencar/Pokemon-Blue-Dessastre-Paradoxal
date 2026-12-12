"""Extract named verified engine methods only for Ruby headless QA."""
from hashlib import sha1
from pathlib import Path
import re
import sys
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.official_rules.prepare_restore import Marshal

BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
def section(raw,name):
    rows=Marshal(raw).read()
    hits=[zlib.decompress(blob).decode("utf8").replace("\r\n","\n") for _,tag,blob in rows if tag==name.encode()]
    if len(hits)!=1: raise ValueError(name)
    return hits[0]

def method(src,name):
    hit=re.findall(rf"^  def {name}(?:\([^\n]*\))?\n.*?^  end\n",src,re.M|re.S)
    if len(hit)!=1: raise ValueError(name)
    return hit[0]

def exact_engine(evidence, target):
    data=evidence.read_bytes()
    if sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()!=BLOB:
        raise ValueError("wrong Decades engine archive")
    scripts=section(data,"Overworld_BattleStarting")
    scope=["WildBattle.start_core(*foe_party)",'battleRules["disablePokeBalls"]',
       'EventHandlers.trigger(:on_start_battle)','EventHandlers.trigger(:on_end_battle, outcome, can_lose)',
       'EventHandlers.trigger(:on_wild_battle_end',"$game_switches[97] == true",
       'rules["canRun"]','rules["expGain"]','rules["moneyGain"]']
    if not all(x in scripts for x in scope):raise ValueError("verified battle API source changed")
    attack=section(data,"Battle_AttackPhase")
    command=section(data,"Battle_CommandPhase")
    setup=section(data,"Battle_StartAndEnd")
    vis=section(data,"Scene_Initialize")
    if not all(x in vis for x in ('@sprites["dataBox_#{i}"]','@sprites["pokemon_#{index}"]')):
        raise ValueError("verified sprite keys changed")
    if not all(x in setup for x in ('rescue BattleAbortedException','@scene.pbEndBattle(@decision)','pbSetSeen(')):
        raise ValueError("verified abort/seen source changed")
    if 'when 0    # Fight' not in command or ':UseMove' not in attack:
        raise ValueError("engine no longer dispatches a committed move as expected")
    # The harness uses only these real numeric-return/loop/abort method bodies.
    # The other engine objects and human UI are supplied as fixtures.
    out="class Battle\n"+"".join(method(setup,n) for n in ("pbAbort","pbStartBattle","pbBattleLoop"))+"end\n"
    with target.open("x",encoding="utf8") as f: f.write(out)
    print("MAPID_GALAR_WEALD_RUNTIME_EXACT_ENGINE_METHODS_OK blob="+BLOB)

if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: galar_weald_v2_battle_engine.py PINNED_SCRIPTS_RXDATA ENGINE_METHODS_RB")
    exact_engine(*map(Path,sys.argv[1:]))
