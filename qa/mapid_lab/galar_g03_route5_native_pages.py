"""Place the four main authored Route 5 contacts on the approved dry bridge road."""
import json,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g04_route5_bridge_stage as bridge
from galar_g03_first_mine_materialize import flags,dry_visual_actor
import galar_g01r_hop_standin as hop

SITES={
 "yell_first":(7511,"trainer_YOUNGSTER",(37,11),(37,12)),
 "yell_second":(7512,"trainer_YOUNGSTER",(38,11),(38,12)),
 "doctor":(7513,"trainer_GENTLEMAN",(39,11),(39,12)),
 "hop":(7514,"trainer_BLUE_GALAR_HOP_QA",(52,12),(52,13))
}
STOCK={"Graphics/Characters/trainer_YOUNGSTER.png":"b82d94b70c283d6ec0d64e23a302df57652b23ce",
       "Graphics/Characters/trainer_GENTLEMAN.png":"51677e0cbebc8bde8a639e753b92856c3d6bdc53",
       "Graphics/Trainers/YOUNGSTER.png":"b430a0a4f6011a9a815b18c7c84d1407cc5b7617"}
PBS=("trainer_types_galar_route05_story.txt","trainers_galar_route05_story.txt")

def stage(stock,approved,archive,out):
    bridge.stage(approved,archive,out)
    before=(out/"Map7015.rxdata").read_bytes()
    role=lab.gon.loads((out/"candidate-role.rxdata").read_bytes())[1]
    m=lab.gon.loads(before).attrs
    original=json.loads((out/"receipt.json").read_bytes())
    lab.need(not m["@events"] and not m["@encounter_list"] and original["open_doors"]==0,
      "Route 5 preimage no longer sealed")
    B={pos for _,_,pos,_ in SITES.values()}
    data=flags(before,role)
    mask=json.loads((approved/(bridge.SLUG+".json")).read_bytes())["geometria"]["visual_mask_rows"]
    dry={p for p,s in data.items() if s and all(f!=15 and t!=10 for f,t in s) and mask[p[1]][p[0]]=="P"}
    def walk(origin):
        dist={origin:0}
        check=[origin]
        for x,y in check:
            for go,dx,dy,back in lab.DIRS:
                p=(x+dx,y+dy)
                if p in dry-B and p not in dist and not any(f&go for f,_ in data[(x,y)]) and not any(f&back for f,_ in data[p]):
                    check.append(p)
                    dist[p]=dist[x,y]+1
        return dist
    ahead=walk(bridge.ENTRY)
    behind=walk(bridge.OUT)
    lab.need(ahead.get(bridge.OUT)==behind.get(bridge.ENTRY)==83 and
       all(dry_visual_actor(before,role,pos,stand,8) and stand in ahead and stand in behind
           for _,_,pos,stand in SITES.values()),"main actor or dry bridge walk obstructed")
    lab.need([ahead[s] for _,_,_,s in SITES.values()]==[36,37,38,52],"actor progression order changed")
    generation={}
    for tag,(eid,name,where,stand) in SITES.items():
        statement=(f"BlueGalarRoute5NativePages.action(:{tag},self) "
                   "if defined?(BlueGalarRoute5NativePages)").encode()
        generation[eid]=pages.action(eid,*where,"GALAR_R05_"+tag.upper(),
                 [pages.cmd(355,0,statement),pages.cmd(0,0)],name)
    final=pages.mount_only_pages(before,generation)
    after=lab.gon.loads(final).attrs
    lab.need(after["@data"]==m["@data"] and not after["@encounter_list"] and
       sorted(after["@events"])==[7511,7512,7513,7514],"lost signed planes or unexpectedly opened a port")
    artifacts={}
    def keep(rel,raw):
        dst=out/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open("xb") as f:f.write(raw)
        artifacts[rel]=lab.sha(raw)
    for rel,expected in STOCK.items():
        raw=(stock/rel).read_bytes()
        lab.need(lab.blob(raw)==expected,"stock stand-in missing or changed")
        keep(rel,raw)
    keep("Graphics/Trainers/BLUE_GALAR_ROUTE5_YELL.png",(stock/"Graphics/Trainers/YOUNGSTER.png").read_bytes())
    s,p=hop.render()
    keep("Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png",s)
    keep("Graphics/Trainers/BLUE_GALAR_ROUTE5_HOP.png",p)
    for name in PBS:
        keep("PBS/"+name,(Path(__file__).with_name("galar_gym_pbs")/name).read_bytes())
    (out/"Map7015.rxdata").write_bytes(final)
    receipt={"map":7015,"map_sha256":lab.sha(final),
       "role_sha256":lab.sha((out/"candidate-role.rxdata").read_bytes()),
       "atlas_sha256":original["atlas_sha256"],"base_sha256":lab.sha(before),"contacts":SITES,
       "grass_count":159,"dry_bridge":83,"stand_in_art":True,"candidate_files":artifacts,
       "pbs_compiled":False,"real_battles":False,"ports_mounted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_ROUTE5_BRIDGE_PAGES_OK contacts=4 grass=159 dry_steps=83 ports=0 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
