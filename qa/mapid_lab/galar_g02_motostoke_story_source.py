"""Validate separate dormant Motostoke catalog rows, not battle/playability."""
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"galar_motostoke_pbs"
def need(value,reason):
    if not value:raise ValueError(reason)

def parse(p):
    rows={}
    key=None
    pok=None
    for raw in p.read_text(encoding="utf8").splitlines():
        line=raw.strip()
        if not line or line.startswith("#"): continue
        if line.startswith("[") and line.endswith("]"):
            key=line[1:-1]
            need(key and key not in rows,"duplicated PBS ID "+key)
            rows[key]=({},[])
            pok=None
        else:
            need(key is not None and " = " in line,"not a supported PBS attribute")
            prop,value=line.split(" = ",1)
            if prop=="Pokemon":
                species,level=value.split(",")
                pok={"species":species,"level":int(level)}
                rows[key][1].append(pok)
            else:
                q=pok if raw[0].isspace() and pok is not None else rows[key][0]
                need(prop not in q,"duplicate PBS field")
                q[prop]=value
    return rows

def stage(out):
    inputs=[SOURCE/"trainer_types_galar_motostoke.txt",SOURCE/"trainers_galar_motostoke.txt",SOURCE/"items_galar_motostoke.txt"]
    types,parties,cards=map(parse,inputs)
    ref=json.loads((ROOT/"galar_motostoke_opening_reference.json").read_text(encoding="utf8"))
    need(ref["maps"]=={"city":7002,"lobby":None,"arena":None,"budew_drop":None} and
         ref["status"]=={"native_mounted":False,"story_active":False,"final_interior_ids":False},
         "native/production state not authenticated")
    A="BLUE_GALAR_BUDEW_YELL_A"
    B="BLUE_GALAR_BUDEW_YELL_B"
    H="BLUE_GALAR_BUDEW_HOP_ALLY"
    need(set(types)=={A,B,H} and all(x[0]["BaseMoney"]=="80" for x in types.values()),"trainer types mismatch")
    yells=[(A+",Recruta",ref["hotel"]["first"][0]),(B+",Recruta",ref["hotel"]["first"][1]),
           (A+",Recruta,1",ref["hotel"]["multi"][0]),(B+",Recruta,1",ref["hotel"]["multi"][1])]
    allies=[(H+",Hop","GROOKEY"),(H+",Hop,1","SCORBUNNY"),(H+",Hop,2","SOBBLE")]
    need(set(parties)=={k for k,_ in yells+allies},"stock trainer key/layout mismatch")
    for k,(species,form,level,reward,scope) in yells:
        ro=parties[k][1]
        need(reward==level*80 and len(ro)==1 and
             ro[0]==({"species":species,"level":level}|({"Form":str(form)} if form else {})),
             "enemies: original species form level drifted, or inserted unverified moves")
    for k,starter in allies:
        expected=ref["hotel"]["ally_core"]+[ref["hotel"]["ally_last"][starter]]
        ro=parties[k][1]
        need(len(ro)==3 and [(p["species"],p["level"],p["Moves"].split(",")) for p in ro]==
             [(species,level,moves) for species,level,moves in expected],"Hop ally order, source moves, or starter mismatch")
    cid="BLUE_GALAR_LEON_LEAGUE_CARD"
    need(list(cards)==[cid] and cards[cid][0]["Pocket"]=="8" and cards[cid][0]["Flags"]=="KeyItem" and
         cards[cid][0]["Price"]=="0" and "FieldUse" not in cards[cid][0],
         "League Card shouldn't override storage or open the Rotomi editors")
    out.write_text(json.dumps(dict(rows=7,types=3,leon_card=1,native=False,partner_active=False,installer=False,
        commit_sources={p.name:sha256(p.read_bytes()).hexdigest() for p in inputs}),sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_MOTOSTOKE_STORY_SOURCE_OK types=3 teams=7 card=1 no_native_battle=true installer=false")

if __name__=="__main__":stage(Path(sys.argv[1]))
