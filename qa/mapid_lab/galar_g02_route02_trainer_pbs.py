"""Validate six Galar-only Route 2 PBS records against the approved reference.

Checks format, exact rosters/moves and key isolation; native compilation,
sprite mapping, events, Journey scaling and payouts are intentionally untested.
"""
import hashlib, json, re, sys
from pathlib import Path
from galar_g02_route2_gameplay_reference import check, main as validate_reference

PINS = {"trainers.txt":"6a4ef92b4477c0980276710bfb02b3316c77fc9b",
        "trainer_types.txt":"0e75d392fffef2ed73fba5e256f42d0dd1c13d03"}
ROOT=Path(__file__).resolve().parent
LEAVES=ROOT/"galar_route02_pbs"
STARTERS=("GROOKEY","SCORBUNNY","SOBBLE")

def parse(data):
    rows={}
    key=None
    for row in data.decode("utf-8-sig").splitlines():
        row=row.strip()
        if not row or row.startswith("#"): continue
        head=re.fullmatch(r"\[([^\]]+)\](?:\s*#.*)?",row)
        if head:
            key=tuple(x.strip() for x in head[1].split(","))
            check(key not in rows,"duplicate PBS key")
            rows[key]=[]
            continue
        check(key is not None and "=" in row,"invalid PBS entry")
        rows[key].append(tuple(x.strip() for x in row.split("=",1)))
    return rows

def verify(base):
    validate_reference(base)
    doc=json.loads((ROOT/"galar_route02_swsh_reference.json").read_bytes())
    types=parse((LEAVES/"trainer_types_galar_route02.txt").read_bytes())
    trainers=parse((LEAVES/"trainers_galar_route02.txt").read_bytes())
    for name,digest in PINS.items():
        stock=(base/name).read_bytes()
        check(hashlib.sha1(f"blob {len(stock)}\0".encode()+stock).hexdigest()==digest,"mismatched stock "+name)
        # Inspect just canonical section keys. Existing legacy sections may
        # have unrelated repeated keys; the authored Galar rows cannot.
        sections=re.findall(r"^\[([^\]]+)\]",stock.decode("utf-8-sig"),re.M)
        protected={tuple(x.strip() for x in key.split(",")) for key in sections}
        authored=types if name=="trainer_types.txt" else trainers
        check(protected and not (protected & authored.keys()),"existing native trainer key would be replaced")
    schedule={
      ("BLUE_GALAR_R02_YOUNGSTER","Jake"):doc["trainers"][0],
      ("BLUE_GALAR_R02_LASS","Lauren"):doc["trainers"][1],
      ("BLUE_GALAR_R02_YOUNGSTER","Benjamin"):doc["trainers"][2]}
    for i,starter in enumerate(STARTERS):
        key=("BLUE_GALAR_R02_HOP","Hop")+((str(i),) if i else ())
        schedule[key]={"team":[*doc["hop"]["first_team"],doc["hop"]["by_player_starter"][starter]],
                       "cash":doc["hop"]["cash_if_win"]}
    check(set(schedule)==set(trainers) and set(types)=={(x[0],) for x in schedule},
          "missing, extra or unreferenced trainer records")
    for k,w in schedule.items():
        exact=[]
        for species,level,moves in w["team"]:
            exact.extend([("Pokemon",f"{species},{level}"),("Moves",",".join(moves))])
        check(trainers[k]==exact,"wrong order, moves, class, or roster "+repr(k))
        t=types[(k[0],)]
        check(len(t)==3 and [x[0] for x in t]==["Name","Gender","BaseMoney"],"unexpected game-wide type properties")
        reward=int(t[-1][1])*max(x[1] for x in w["team"])
        check(reward==w["cash"],"incorrect unscaled base payout "+repr(k))
    print("MAPID_GALAR_G02_R02_TRAINER_PBS_OK regular=3 hop_variants=3 exact_moves=true prototype_payouts=true mounted=false")

if __name__=="__main__":
    verify(Path(sys.argv[1]))
