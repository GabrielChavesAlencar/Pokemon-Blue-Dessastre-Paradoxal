"""Cyllage detached trace; approved gym raster and donor remain private."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="2691abdc055c4844a50975be4ef76879f8f3ccf5dfd53cf30056af6743329893"
SHOW="e0693533648cafe95776cabf584ee9f21189db69ff318289fc2ea82c4113393b"
COL="53ea72cf720e3afeedd1f8328d2086b877e3f865651dd42547bf78a5abbb17a3"
PORTS={"CENTRO":(1,5026,[[9,12],[9,13]],[7,9]),"GINASIO":(2,5057,[[24,6],[24,7]],[12,21]),
       "R08_BAIXA":(3,5115,[[16,26],[16,25]],[10,1]),"BICICLETA":(4,5088,[[16,9],[16,10]],[7,9]),
       "R10":(5,5117,[[17,0],[17,1]],[16,25])}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def walk(start,dry):
    q=deque([start]);d={start:0}
    need(start in dry,"blocked origin")
    while q:
        x,y=q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in dry and p not in d:d[p]=d[x,y]+1;q.append(p)
    return d

def verify(a):
    need((a["private_only"],a["id"],a["dims"])==(True,5045,[101,80]),"wrong approved draft")
    p=a["ports"];need(set(p)==set(PORTS),"unexpected draft role")
    for k in PORTS:
        need(tuple(p[k][v] for v in ("event","target","native","target_landing"))==PORTS[k],"port role drift")
    need(p["R08_BAIXA"]["approved_R08_V2_landing"]==[31,1] and
         p["R10"]["approved_R10_V1_landing"]==[49,104],"neighbor artwork contract drift")
    dry={tuple(q) for q in a["walkable"]};d=walk((58,78),dry)
    need(d.keys()==dry and len(dry)==len(a["walkable"])==1278 and
         all(0<=x<101 and 0<=y<80 for x,y in dry),"walkable component changed")
    need({(x,y) for x,y in dry if x in (0,100) or y in (0,79)}=={(58,79)},"new exit")
    need(not ({(10,40),(12,72),(31,21),(42,8),(1,50),(96,32)}&dry),"coast or cave bypass")
    need([d.get(tuple(p[k]["draft"][1])) for k in ("CENTRO","GINASIO","BICICLETA","R10")]==
         [35,66,33,100] and p["GINASIO"]["draft"]==[[87,64],[87,65]],"building access drift")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_cyllage as c
    import kalos_cyllage_field as f
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,c,f)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5045]["symbol"]=="CYLLAGE" and rows[5045]["geometry_sha256"]==GEOM,"catalog drift")
    baseline=b.opening_layouts(cyllage_mode=True)
    field=b.opening_layouts(cyllage_mode=True,field_mode=True)
    view=field["CYLLAGE"]; keys={rows[v[1]]["symbol"] for v in PORTS.values()}
    need(set(view["links"])==keys and set(baseline["CYLLAGE"]["links"])==
         {rows[PORTS[k][1]]["symbol"] for k in ("CENTRO","GINASIO","R08_BAIXA")},"base / field gateway difference")
    need(len(view["local_tile_slots"])==27 and all(len(y)==37 for y in view["local_tile_slots"]),"source dimensions")
    for _,id,tiles,landing in PORTS.values():
        key=rows[id]["symbol"];o=view["links"][key];peer=field[key]["links"]["CYLLAGE"]
        need([o["trigger"],o["standing"]]==tiles and peer["standing"]==landing,"pinned destination drift")
    need(c.GATE==("R08_BAIXA","CYLLAGE") and f.GATE==("CYLLAGE","R10"),"guard direction changed")
    for m,marker in ((c,'BlueKalosCyllage.coast_open?'),(f,'BlueKalosCyllageField.route_open?')):
        need(marker in Path(m.__file__).read_text(),"guard source changed")

if __name__=="__main__":
    data=Path(__file__).with_name("cyllage-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"wrong approved draft snapshot")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_CYLLAGE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5045,preview_sha256=SHOW,reachable=1278,dry_from_south=[35,66,33,100],gym_target=5057,
            r10_sealed=True,source_guards_preserved=True,raster_in_ci=False,altered_events=0,native=False,published=False),sort_keys=True))
