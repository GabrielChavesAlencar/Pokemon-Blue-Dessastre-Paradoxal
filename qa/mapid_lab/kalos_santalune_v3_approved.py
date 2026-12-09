"""Detached visual and source contract. GitHub payload has no raster or donor archive."""
import argparse
import ast
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
R03="25b59d096b79f270e45ab4ff32b7801c22f68432"
V2="f4cfb36577b4a745d14a7094a7cfb7030351d2ba3a936773b95dff87616b4b4f"
V3="88faea080e569c950e19a49f85c7966dc1ed2c2c6264003e9804338f9e31c269"
PREVIEW="0167581bad46eca9817670ca56f1abb13411a6a156496e4ad8c9514af90f97dd"
MAP_V2="372597852a465c59e7673ed622ee2f52cde8e59d870edde0c0112d116143f955"
MAP_V3="e7756867e364a15369f879f49dc1a1c70d2d6f3db89b461470e996ca1b5242a0"
GEOM="3c4be1dcf8d6defdcef08c465f1f5d1e69cbbe9e3f8268c3851a5755eb1f30c7"
W,H=148,105
BOX=(112,2,135,25)
DRY={"grass","path","plaza","step","court","threshold","door"}

def need(b,m):
    if not b:
        raise ValueError(m)

def sha(b):
    return sha256(b).hexdigest()

def stable(d):
    return json.dumps(d,sort_keys=True,separators=(",",":")).encode()

def structure(a,b):
    need(a["extent"]==b["extent"]==[W,H] and len(a["cells"])==len(b["cells"])==W*H,"city extent")
    need({k:v for k,v in a.items() if k not in ("kit_entries","cells")}==
         {k:v for k,v in b.items() if k not in ("kit_entries","cells")},"structure changed")
    need(all(x[:3]==y[:3] for x,y in zip(a["cells"],b["cells"])),"collision tags differ")
    dif=[i for i,(x,y) in enumerate(zip(a["cells"],b["cells"])) if x!=y]
    need(len(dif)==558,"wrong cell diff")
    return dict(ports=b["ports"],extent=b["extent"],source=b["source"],map_geometry=b["map_geometry"],
                v2_sha256=V2,v3_sha256=V3,preview_sha256=PREVIEW,changed_indices=dif,
                labels=b["features"]["houses"],semantics=[x[2] for x in b["cells"]])

def make(old,new,out):
    from PIL import Image, ImageChops
    source=old/"cells-v2.json",new/"cells-v3.json"
    raw=[p.read_bytes() for p in source]
    need([sha(x) for x in raw]==[V2,V3],"unapproved data")
    need(sha((new/"Kalos-Santalune-V3-comparacao.png").read_bytes())==PREVIEW,"preview drift")
    files=old/"Kalos-Santalune-V2-mapa.png",new/"Kalos-Santalune-V3-mapa.png"
    need([sha(x.read_bytes()) for x in files]==[MAP_V2,MAP_V3],"unapproved image")
    im=[Image.open(x).convert("RGB") for x in files]
    need([i.size for i in im]==[(W*32,H*32)]*2,"image extent")
    x,y,xx,yy=BOX
    box=(x*32,y*32,(xx+1)*32,(yy+1)*32)
    diff=ImageChops.difference(*im)
    restore=im[0].copy();restore.paste(im[1].crop(box),box[:2])
    need(restore.tobytes()==im[1].tobytes(),"pixels changed outside gym")
    changed=sum(px!=(0,0,0) for px in diff.crop(box).get_flattened_data())
    need(changed==537692,"pixel count drift")
    doc=structure(*(json.loads(v) for v in raw));doc["changed_pixels_local"]=changed
    geometry(doc)
    out.write_bytes(stable(doc))
    print("SANTALUNE_V3_LOCAL_EXACT_OK changed_cells=558 changed_pixels=537692 outside=0")

def geometry(p):
    need(p["source"]==PIN and p["extent"]==[W,H] and p["map_geometry"]==[5008,[33,24],GEOM],"source map changed")
    need([p[k] for k in ("v2_sha256","v3_sha256","preview_sha256")]==[V2,V3,PREVIEW],"unapproved payload")
    d=p["changed_indices"];need(len(d)==len(set(d))==558 and p["changed_pixels_local"]==537692,"wrong diff receipt")
    a,b,c,e=BOX
    need(all(a<=i%W<=c and b<=i//W<=e for i in d),"outside-gym edit")
    need(p["labels"]["gym"]==list(BOX),"gym ownership")
    tags=p["semantics"];need(len(tags)==W*H,"wrong layer size")
    dry={(i%W,i//W) for i,t in enumerate(tags) if t in DRY}
    doors={(i%W,i//W) for i,t in enumerate(tags) if t=="door"}
    need(doors=={(117,79),(123,25)},"unexpected door")
    border={(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}
    ps=p["ports"]
    need(border=={(115,104)} and (51,0) not in dry and (147,36) not in dry,"closed boundary opened")
    need(ps["CENTRO"]["draft"]==[[117,79],[117,80]] and ps["GINASIO"]["draft"]==[[123,25],[123,26]],"door drift")
    start=(115,103);need(start in dry,"blocked south approach")
    q=deque([start]);dists={start:0}
    while q:
        x,y=q.popleft()
        for n in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if n in dry and n not in dists:
                dists[n]=dists[x,y]+1;q.append(n)
    need(dists.get((117,80))==25 and dists.get((123,26))==137 and doors<=dists.keys(),"door approach drift")
    need(dists.get((51,6))==165 and (51,1) not in dry and dists.get((142,36))==146,"boundary apron drift")

def source(p,base,r03):
    def sha_head(f):
        return subprocess.check_output(["git","-C",str(f),"rev-parse","HEAD"],text=True).strip()
    need(sha_head(base)==PIN and sha_head(r03)==R03,"source branch drift")
    sys.path[:0]=[str(base/"qa/kalos_fossil_windows"),str(base/"scripts/regions"),str(base)]
    import kalos_opening_bundle as b
    need(Path(b.__file__).resolve().is_relative_to(base),"wrong source import")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={row["symbol"]:row for row in reg["maps"]}
    need(reg["source"]==PIN and ids["SANTALUNE"]["geometry_sha256"]==GEOM,"source registry drift")
    ps=p["ports"]
    lay=b.opening_layouts()
    need(set(lay["SANTALUNE"]["links"])=={"R03","CENTRO","GINASIO"},"opening route inventory")
    def shape(row):return [row["trigger"],row["standing"]]
    for area,peer in (("R03","peer_source"),("CENTRO","peer"),("GINASIO","peer")):
        need(ps[area]["ours"][0]==ids["SANTALUNE"]["id"]==5008 and ps[area][peer][0]==ids[area]["id"],"peer id drift")
        need(shape(lay["SANTALUNE"]["links"][area])==ps[area]["ours"][1:] and
             shape(lay[area]["links"]["SANTALUNE"])==ps[area][peer][1:],"stock links changed")
    post=b.opening_layouts(post_viola=True)
    need(shape(post["SANTALUNE"]["links"]["R04"])==ps["R04"]["ours"][1:] and
         shape(post["R04"]["links"]["SANTALUNE"])==ps["R04"]["peer_source_and_v2"][1:]
         and "R22" not in post["SANTALUNE"]["links"],"separate R04/R22 condition changed")
    r03script=(r03/"qa/mapid_lab/kalos_r03_approved.py").read_text(encoding="utf-8")
    ports=[ast.literal_eval(n.value) for n in ast.parse(r03script).body if isinstance(n,ast.Assign)
           and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="PORTS"]
    need(len(ports)==1 and [list(x) for x in ports[0][5008]]==ps["R03"]["peer_approved"][1:],"approved R03 drift")

if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("dirs",nargs=3,type=Path)
    arg.add_argument("--make",action="store_true")
    a=arg.parse_args();x,y,z=a.dirs
    if a.make:make(x,y,z)
    else:
        import gzip,base64
        raw=gzip.decompress(base64.b64decode(z.read_bytes(),validate=True));p=json.loads(raw)
        geometry(p);source(p,x.resolve(strict=True),y.resolve(strict=True))
        print("KALOS_SANTALUNE_APPROVED_V3_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5008,preview_sha256=PREVIEW,gym_to=5010,center_to=5009,city_exits_added=0,
            sealed_preview=["R04","R22"],dry_to_center=25,dry_to_gym=137,
            changes_gym_only=558,raster_replayed_in_ci=False,native=False,published=False),sort_keys=True))
