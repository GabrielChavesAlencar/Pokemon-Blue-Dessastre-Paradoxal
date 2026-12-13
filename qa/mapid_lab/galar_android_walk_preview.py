"""Stage only the reviewed three-map walkable Galar corridor for future JoiPlay QA.

Builds a detached data pack. It never accepts a live game or save directory
and never starts, installs or upgrades anything.
"""
from collections import deque
from hashlib import sha256
import json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_wedgehurst_v1_opening_trio as exact

IDS=(7000,7011,7001)
OPEN={(7000,32,0,8),(7011,14,25,1),(7011,17,0,8),(7001,16,46,1)}
SIZE={7000:(51,33),7011:(30,26),7001:(56,47)}
SPAWN=[7000,42,16,2]
GOALS=(tuple(SPAWN[:3]),(7001,14,42))

def require(ok,why):
    if not ok:
        raise ValueError(why)

def file_sha(p):return sha256(p.read_bytes()).hexdigest()

def stage(art,archive,out):
    root=lab.gon.ROOT
    require(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
      and not out.resolve().is_relative_to(root),"only fresh hosted scratch")
    exact.stage(art,archive,out)
    ctx=lab.gon
    data=out/"Data"
    roles=ctx.loads((data/"Tilesets.rxdata").read_bytes())
    conn=ctx.loads((data/"map_connections.dat").read_bytes())
    require(conn==exact.WIRE and len(roles)==4,"map wiring or role count differs")
    pins={}
    allowed={}
    edges={}
    all_boundary=[]
    for i,m in enumerate(IDS,1):
        path=data/f"Map{m}.rxdata"
        a=ctx.loads(path.read_bytes()).attrs
        w,h=SIZE[m]
        require((a["@width"],a["@height"],a["@tileset_id"])==(w,h,i)
          and not a["@events"] and not a["@encounter_list"],"not the sealed walk-only candidate")
        role=roles[i].attrs
        require(role["@id"]==i and role["@tileset_name"]==f"QA_Galar_Peer_{m}".encode(),
          "wrong approved atlas role")
        atlas=out/"Graphics"/"Tilesets"/(role["@tileset_name"].decode()+".png")
        with Image.open(atlas) as im:
            require(im.width==256 and im.height%32==0,"wrong atlas grid")
            image=[im.width,im.height]
        dim,tiles=ctx.table_values(a["@data"])
        flags=ctx.table_values(role["@passages"])[1]
        terrain=ctx.table_values(role["@terrain_tags"])[1]
        require(dim==(3,w,h,3),"native map shape mismatch")
        per={}
        for y in range(h):
            for x in range(w):
                values=[tiles[l*w*h+y*w+x] for l in range(3)]
                values=[n for n in values if n]
                p=[flags[n]&15 for n in values]
                if not p or any(k==15 for k in p) or any(terrain[n]==10 for n in values):
                    # The trial checks a dry corridor only, not natural spawns.
                    continue
                key=(m,x,y)
                allowed[key]=p
                for bit,dx,dy,other in lab.DIRS:
                    if (not (0<=x+dx<w and 0<=y+dy<h)) and all((f&bit)==0 for f in p):
                        all_boundary.append((m,x,y,bit))
        pins[str(m)]={"data_sha256":file_sha(path),"atlas_sha256":file_sha(atlas),"atlas_px":image}
    require(set(all_boundary)==OPEN and len(all_boundary)==4,"unexpected opening to a different map")
    teleport={
      ((7000,32,0),8):(7011,14,25),((7011,14,25),1):(7000,32,0),
      ((7011,17,0),8):(7001,16,46),((7001,16,46),1):(7011,17,0)}
    for (m,x,y),f in allowed.items():
        k=(m,x,y)
        edges[k]=[]
        for bit,dx,dy,op in lab.DIRS:
            q=teleport.get((k,bit),(m,x+dx,y+dy))
            if all(v&bit==0 for v in f) and q in allowed and all(v&op==0 for v in allowed[q]):
                edges[k].append(q)
    def walk(a,b):
        seen={a:0}
        q=deque([a])
        while q:
            k=q.popleft()
            for n in edges.get(k,[]):
                if n in seen:continue
                seen[n]=seen[k]+1;q.append(n)
        return seen.get(b)
    there=walk(GOALS[0],GOALS[1])
    back=walk(GOALS[1],GOALS[0])
    require(there==back and isinstance(there,int) and there>0,"no verified dry round trip")
    report={"schema":"galar-android-walk-only-preflight-v1","maps":pins,
      "candidate_start_if_isolated":SPAWN,"dry_round_trip_steps":[there,back],
      "stock_encounters_added":0,"event_pages_added":0,"mobile_started":False,"saves_read_or_written":False,
      "installer_available":False,"required_mobile_preflight":["exact_device_base_id_collision_scan",
        "append_only_role_and_connections_verification","separate_save_namespace",
        "joiPlay_render_and_movement"],"forbidden":["overwrite_existing_profile","copy_personal_save","activate_campaign"]}
    (out/"android-walk-receipt.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_ANDROID_WALK_SOURCE_OK maps=3 seams=2 dry_each_way="+str(there)+" device=false installer=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
