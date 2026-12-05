"""Produce wire samples from the exact runtime encoder, no project filesystem writes."""
from pathlib import Path
import re
import runpy
import sys

p=Path(__file__).with_name("galar_b03_bede_runtime_data.py")
tree=__import__("ast").parse(p.read_text(encoding="utf8"))
# Lift only pure wire encoding functions/constants so tests don't import game tooling.
keep={"wire","encode_expectations","encode_result","WIRE_MAGIC","MOVE_FIELDS","NUMERIC"}
nodes=[n for n in tree.body if getattr(n,"name",None) in keep or
    getattr(n,"targets",None) and getattr(n.targets[0],"id",None) in keep]
tree.body=nodes
def check(ok, msg):
    if not ok:
        raise ValueError(msg)
from galar_b03_bede_mine_roster import CANON, TEAM
scope={"check":check,"CANON":CANON}
exec(compile(tree,"wire fixture transport","exec"),scope)
team=[[p.species,p.level,0 if p.gender=="male" else 1,list(p.moves)] for p in TEAM]
moves={k:{"name":d[0],"type":d[1],"category":2 if k=="TICKLE" else 0 if k=="POUND" else 1,
          "power":d[2] or 0,"accuracy":0 if k=="DISARMINGVOICE" else 100,"pp":d[3],
          "priority":0,"target":"NearOther","function":d[5],"flags":["CanProtect","Sound"],"effect":d[4] or 0}
       for k,d in CANON.items()}
if sys.argv[1]=="input":
    sys.stdout.buffer.write(scope["encode_expectations"]({"moves":moves,"party":team}))
elif sys.argv[1]=="expected":
    sys.stdout.buffer.write(scope["encode_result"]("0123456789abcdef01234567",team))
else:
    raise SystemExit("unknown fixture mode")
