"""Build exact approved Hulbury story rooms as safely disconnected native data roles."""
import io,json,os,re,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

DIRECTION={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
OPPOSITE={2:8,4:6,6:4,8:2}
STADIUM_PAIRINGS=(
  ("lobby",1,"mission",0,"nessa_lighthouse_and_mission_entry","mission_reset_on_exit"),
  ("mission",1,"arena",0,"signed_circuit_solved","return_without_reward"),
)

def stadium_actions(compiled,proofs):
    """Derive paired Action contracts, with no numeric targets or live warps."""
    def endpoint(name,number):
        cap,stand,face=proofs[name]["doors"][number]
        dx,dy=DIRECTION[face]
        lab.need((stand[0]+dx,stand[1]+dy)==tuple(cap),"Hulbury action does not face its signed cap")
        body,role=compiled[name]
        check_cell(body,role,tuple(cap),tuple(stand),face)
        return {"role":name,"map_sha256":proofs[name]["map_sha256"],"cap":cap,"stand":stand,"face":face}
    pairs=[]
    for left,li,right,ri,entry,back in STADIUM_PAIRINGS:
        a,b=endpoint(left,li),endpoint(right,ri)
        lab.need(OPPOSITE[a["face"]]==b["face"],"Hulbury reciprocal directions differ")
        def action(src,dst,guard):
            return {"source":src,"destination_role":dst["role"],"destination_id":None,
                    "destination_map_sha256":dst["map_sha256"],"arrival":dst["stand"],
                    "arrival_face":OPPOSITE[dst["face"]],"trigger":"action","requires":guard,
                    "active":False}
        pairs += [action(a,b,entry),action(b,a,back)]
    lab.need(len(pairs)==4 and len({(v["source"]["role"],tuple(v["source"]["cap"])) for v in pairs})==4,
       "duplicate Hulbury action endpoints")
    return pairs

def stage(approved,archive,out):
    root=lab.gon.ROOT
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
        and not out.resolve().is_relative_to(root),"fresh hosted scratch required")
    rules=json.loads(Path(__file__).with_name("galar_hulbury_approved_rooms.json").read_bytes())
    contract=(root/"scripts/regions/GalarFirstGymMissionContacts.rb").read_text("utf8")
    keys=re.findall(r"(red_[123]|yellow_[12]|blue_[12]):\[:(red|yellow|blue),(\d+),(\d+)\]",contract)
    lab.need(len(keys)==7 and len({k for k,_,_,_ in keys})==7 and
       [[int(x),int(y)] for _,_,x,y in keys]==rules["12-hulbury-mission-v1"]["landmarks"],
       "valve positions do not match the stock mission contact contract")
    _,template,tables=lab.donor_interior(archive)
    proofs={}
    compiled={}
    out.mkdir()
    for slug,p in rules.items():
        source=(approved/(slug+".json")).read_bytes()
        png=(approved/(slug+".png")).read_bytes()
        meta=json.loads(source)
        w,h=p["grid"]
        lab.need([lab.blob(source),lab.blob(png)]==p["pins"] and meta["grid"]==p["grid"] and
          meta["tile_px"]==32 and meta["visual_only"] is True and meta["portals"]==p["portals"] and
          [q["xy"] for q in meta["landmarks"]]==p["landmarks"],"wrong exact room: "+slug)
        im=Image.open(io.BytesIO(png)).convert("RGBA")
        lab.need(im.size==(32*w,32*h) and im.getchannel("A").getextrema()==(255,255),"wrong exact source surface")
        floor=set()
        for left,y,right in meta["walkable_row_spans"]:
            lab.need(0<=left<=right<w and 0<=y<h,"illegal approved row span")
            for x in range(left,right+1):
                if 0<x<w-1 and 0<y<h-1:
                    lab.need((x,y) not in floor,"overlapping approved row span")
                    floor.add((x,y))
        for cap,stand,facing in p["doors"]:
            floor.discard(tuple(cap))
            lab.need(tuple(stand) in floor,"door has no dry frontage")
        origin=tuple(p["doors"][0][1])
        dist=lab.distances(origin,floor)
        end=tuple(p["doors"][-1][1])
        lab.need(len(dist)==len(floor)==p["cells"] and dist.get(end)==p["dock"] and
          lab.distances(end,floor).get(origin)==p["dock"] and
          [dist.get(tuple(xy)) for xy in p["landmarks"]]==p["witness"],"lost signed landing or story contact: "+slug)
        flags=[[15]*w for _ in range(h)]
        for x,y in floor:
            flags[y][x]=sum(mask for mask,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
        role_name="QA_Galar_Hulbury_"+p["tag"]
        body,role,atlas=lab.layer.materialize(visual.render_layers(im,floor,set(),w,h),
                     flags,set(),template,tables,1,role_name)
        m=lab.gon.loads(body).attrs
        dim,ids=lab.gon.table_values(m["@data"])
        passable=lab.gon.table_values(role.attrs["@passages"])[1]
        terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dim==(3,w,h,3) and not m["@events"] and not m["@encounter_list"] and
          all(t==0 or ((passable[t]&15)==flags[(i//w)%h][i%w] and terrain[t]!=10)
              for i,t in enumerate(ids)),"sealed map altered traversal or enabled encounters: "+slug)
        for cap,stand,facing in p["doors"]:
            check_cell(body,role,tuple(cap),tuple(stand),facing)
        r=lab.gon.serialize([None,role])
        a=lab.visual.png(atlas)
        (out/(p["tag"]+".rxdata")).write_bytes(body)
        (out/(p["tag"]+"-tileset.rxdata")).write_bytes(r)
        (out/(role_name+".png")).write_bytes(a)
        compiled[p["tag"]]=(body,role)
        proofs[p["tag"]]={"map_sha256":lab.sha(body),"role_sha256":lab.sha(r),"atlas_sha256":lab.sha(a),
                          "doors":p["doors"],"landmarks":p["landmarks"],"seal":True,"map_id":None}
    actions=stadium_actions(compiled,proofs)
    (out/"receipt.json").write_text(json.dumps({"rooms":proofs,"valves":keys,"roles_reserved":False,
      "stadium_interior_actions":actions,"external_doors_enabled":False,"active_warps":0,
      "circuit_live":False,"captains_table_reward_live":False,"native":False,"installer":False},
                                     sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_HULBURY_STORY_ROLES_OK rooms=4 valves=7 thresholds=6 native=false installer=false")
    print("MAPID_GALAR_HULBURY_STADIUM_PAIR_CONTRACT_OK reciprocal_pairs=2 action_roles=4 active_warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
