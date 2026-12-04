"""Detached authored Plank Bridge mask. No RPG serialization or live map lookup."""
import ast
from collections import deque
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
KEY="alola:usum:mahalo_plank_bridge"
SIZE=(27,23)
WALK=frozenset("GDLMR")
ROLES={"G":385,"D":490,"B":859,"K":1171,"C":1185,"W":96,"L":1628,"M":1629,"R":1630}
PROBES={"G":(0,0,0),"D":(0,0,0),"B":(15,0,0),"K":(15,0,4),"C":(15,0,4),
        "W":(15,0,7),"L":(0,0,17),"M":(0,0,17),"R":(0,0,17)}
PHASES=("intact","collapsed","rebuilt")
ANCHORS={
    "south_approach":(13,21),"north_approach":(13,1),"capped_south":(13,22),
    "capped_north":(13,0),"south_viewing_area":(13,19),"middle_deck_reference":(13,11),
    "north_bank_viewing_area":(13,3),
}

def need(value,message):
    if not value: raise ValueError(message)

def palette_pins(source=None):
    if source is None:
        source=(HERE/"alola_iki_stage.py").read_text(encoding="utf8")
    assignments=[item for item in ast.parse(source).body if isinstance(item,ast.Assign)
                 and any(isinstance(target,ast.Name) and target.id=="PALETTE_HASHES"
                         for target in item.targets)]
    need(len(assignments)==1,"could not identify exact existing Kanto palette pins")
    return ast.literal_eval(assignments[0].value)

def check_plan(p):
    need(p["schema"]==1 and p["key"]==KEY and p["status"]=="detached_grid_only" and
         tuple(p["size"])==SIZE and p["map_id"] is None and p["events"]==p["connections"]==[],
         "draft must stay detached, unassigned and empty of events")
    need(p["symbolic_neighbors"]=={"south":"alola:usum:mahalo_trail",
                                    "north":"alola:usum:ruins_of_conflict"} and
         {k:tuple(v) for k,v in p["anchors"].items()}==ANCHORS,
         "draft cannot reassign source identity or reference points")
    roles=p["role_tiles"]
    pins=p["palette"]
    need(roles==ROLES and {k:tuple(v) for k,v in pins["probes"].items()}==PROBES and
         pins["owner"]=="kanto:frlg:pallet_town/Outside" and
         pins["source_archive_sha256"]=="48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683",
         "unsupported substitute graphics or collision metadata")
    need({"art":pins["art_sha256"],"@passages":pins["passages_sha256"],
          "@priorities":pins["priorities_sha256"],"@terrain_tags":pins["terrain_sha256"]}
         ==palette_pins(),"approved Kanto palette pins changed")

def build(p,phase):
    check_plan(p)
    need(phase in PHASES,"unknown layout phase")
    w,h=SIZE
    q=p["layout"]
    x=q["bridge_center"]; lo,hi=q["north_lip"],q["south_lip"]
    need((x,q["deck_half_width"],lo,hi,tuple(q["river_rows"]),tuple(q["collapse_rows"]),tuple(q["hole_rows"]))==
         (13,1,5,17,(6,16),(9,13),(10,12)), "provisional grid bounds or phase shift changed")
    out=[["G"]*w for _ in range(h)]
    for y in range(h):
        for i in range(w):
            if i in (0,w-1) or y in (0,h-1):
                out[y][i]="B"
            elif y in (lo,hi):
                out[y][i]="K"
            elif lo<y<hi:
                out[y][i]="W"
            elif abs(i-x)<=2:
                out[y][i]="D"
    for a,b,c,d in q["rock_outcrops"]:
        need(1<=a<=c<w-1 and lo<b<=d<hi,"outcrop outside proposed ravine")
        for row in range(b,d+1):
            for col in range(a,c+1):
                need(abs(col-x)>2 and out[row][col]=="W","outcrop overlaps collision spine")
                out[row][col]="C"
    for col,row in q["bushes"]:
        need(0<col<w-1 and 0<row<h-1 and out[row][col]=="G","bush obstructs path or ravine")
        out[row][col]="B"
    for y in range(lo,hi+1):
        out[y][x-2]=out[y][x+2]="C"  # conceptual rocky guard; no unverified rope piece
        out[y][x-1:x+2]=list("LMR")
    if phase=="collapsed":
        for y in range(q["collapse_rows"][0],q["collapse_rows"][1]+1):
            out[y][x-1:x+2]=list("WWW" if q["hole_rows"][0]<=y<=q["hole_rows"][1] else "CCC")
    return tuple("".join(row) for row in out)

def around(x,y):
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def reach(start,allowed):
    need(start in allowed,"missing inboard approach")
    seen,q={start},deque([start])
    while q:
        at=q.popleft()
        for n in around(*at):
            if n in allowed and n not in seen:
                seen.add(n);q.append(n)
    return seen

def verify(mask,phase):
    w,h=SIZE
    need(len(mask)==h and all(len(row)==w and set(row)<=set(ROLES) for row in mask),
         "invalid grid dimensions or symbol")
    scan=lambda symbols:{(x,y) for y,row in enumerate(mask) for x,v in enumerate(row) if v in symbols}
    dry,water=scan(WALK),scan("W")
    south,north=ANCHORS["south_approach"],ANCHORS["north_approach"]
    need(all(not(x==0 or x==w-1 or y==0 or y==h-1) for x,y in dry),
         "unsupported open edge or exit")
    need(all(n not in water for p in dry for n in around(*p)),
         "an ordinary walking cell contacts the water candidate; Surf boundary unproven")
    need(all(mask[y][13] not in WALK for _,y in (ANCHORS["capped_south"],ANCHORS["capped_north"])),
         "open cap on a detached draft")
    a,b=reach(south,dry),reach(north,dry)
    if phase=="collapsed":
        need(not a&b and a|b==dry and ANCHORS["middle_deck_reference"] not in dry,
             "collapsed deck has shortcut, orphan cell or live central stand")
        need(all(mask[y][12:15]==("WWW" if 10<=y<=12 else "CCC") for y in range(9,14)),
             "collapse affects different cells")
    else:
        need(a==b==dry and {(13,y) for y in range(1,h-1)}<=a,
             "intact/rebuilt geometry has no continuous spine")
    need(ANCHORS["south_viewing_area"] in a and ANCHORS["north_bank_viewing_area"] in b,
         "stable viewing footholds were lost")
    return {"walkable":len(dry),"water":len(water),"components":1 if a==b else 2,
            "mask_sha256":sha256(("\n".join(mask)+"\n").encode("ascii")).hexdigest()}

def main():
    p=json.loads((HERE/"alola_bridge_mask_draft.json").read_text(encoding="utf8"))
    phases={name:build(p,name) for name in PHASES}
    need(phases["intact"]==phases["rebuilt"],"repair must restore the same footprint")
    report={name:verify(mask,name) for name,mask in phases.items()}
    print("MAPID_ALOLA_PLANK_BRIDGE_DETACHED_MASK_OK",json.dumps(report,sort_keys=True))

if __name__=="__main__":
    main()
