"""Stage one shared Rose Tower lift and keep story-policy transport dormant."""
from pathlib import Path
from hashlib import sha256
import io,json,os,sys
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g06_wyndon_facilities_source as public
import galar_g06_wyndon_tower_plant_rooms as tower
import galar_g06_finale_scene_contacts as finale
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_axewell_riverbank_pair import plane

LIFT="27-rose-tower-elevador-v1"
ROOF="27-rose-tower-oleana-v1"
ROWS={
 "enter_shared_lift":{"role":"reception","id":7673,"cap":(15,7),"stand":(15,8),"face":8,"inland":(15,9)},
 "exit_shared_lift":{"role":"shared_lift","id":7674,"cap":(15,5),"stand":(15,6),"face":8,"inland":(15,7)},
 "roof_to_shared_lift":{"role":"roof","id":7675,"cap":(17,22),"stand":(17,21),"face":2,"inland":(17,20)}
}
# The only lift door is reused for all three encounters. These are role links
# under an absent future story policy, never four simultaneous map warps.
MATRIX={
 "lobby_to_lift":{"source":"enter_shared_lift","destination":"exit_shared_lift","ledger":"post_lobby_guard"},
 "lift_to_lobby":{"source":"exit_shared_lift","destination":"enter_shared_lift","ledger":"before_authorized_ascent"},
 "lift_to_roof":{"source":"exit_shared_lift","destination":"roof_to_shared_lift","ledger":"three_lift_rounds"},
 "roof_to_lift":{"source":"roof_to_shared_lift","destination":"exit_shared_lift","ledger":"authorized_roof_return"}
}
def sha(raw):return sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)

def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.exists() and not out.is_symlink(),"isolated source preimages only")
    rece=t/"wyndon-rose-lift-public";base=t/"wyndon-rose-lift-rooms";actors=t/"wyndon-rose-lift-actors"
    public.stage(art,seed,rece);tower.stage(art,seed,base);finale.stage(base,actors)
    pub,fac,st=[json.loads((x/"receipt.json").read_bytes()) for x in (rece,base,actors)]
    ck(not any(x["native"] or x["installer"] for x in (pub,fac,st)) and fac["lift_rooms"]==1 and
       st["new_transfers"]==0 and not st["armed"] and not fac["hall_room_added"],"expected detached facilities only")
    l=st["contacts"]["rose_lift"];r=st["contacts"]["oleana"]
    ck(l["event"]==7651 and l["scene_keys"]==["tower_elevator"] and r["event"]==7652 and
       r["scene_keys"]==["oleana","leon_reunited"] and l["board"]==LIFT and r["board"]==ROOF,
       "active actor source is not the signed staged story set")
    rr=pub["rooms"]["rose_reception"];lm=fac["rooms"][LIFT];rm=fac["rooms"][ROOF]
    ck(rr["map_id"] is None and lm["mapid"] is None and rm["mapid"] is None and
       rr["caps"]["elevator"]==[[15,7],[15,8],8],"Rose preferred approach changed")
    # Exact approved central lift opening and roof landing, never the two
    # decorative satellite lift silhouettes or rooftop glass boundary.
    for slug,samples in ((LIFT,{(15,5):(44,71,91),(15,6):(114,136,166),(15,7):(99,121,151)}),
                         (ROOF,{(17,22):(36,55,79),(17,21):(76,115,144),(17,20):(82,121,150)})):
        raw=(art/(slug+".png")).read_bytes();meta=json.loads((art/(slug+".json")).read_bytes())
        ck(lab.blob(raw)==fac["rooms"][slug]["approved_png_git_blob"] and
           meta["map_id"] is None and not meta["warps"],"raw owned Rose surface changed")
        im=Image.open(io.BytesIO(raw)).convert("RGB");p=im.load()
        ck(all(p[x*32+16,y*32+16]==c for (x,y),c in samples.items()),"central authored contact not proven")
    raws={
      "reception":load_checked(rece,"rose_reception.rxdata",rr["files"]["rose_reception.rxdata"]),
      "shared_lift":load_checked(actors,"rose_lift.candidate.rxdata",l["map_after"]),
      "roof":load_checked(actors,"oleana.candidate.rxdata",r["map_after"])
    }
    roles={
      "reception":native.loads(load_checked(rece,"rose_reception-role.rxdata",rr["files"]["rose_reception-role.rxdata"]))[1],
      "shared_lift":native.loads((base/(LIFT+"-role.rxdata")).read_bytes())[1],
      "roof":native.loads((base/(ROOF+"-role.rxdata")).read_bytes())[1]
    }
    ck(st["contacts"]["rose_lift"]["xy"]==[15,8] and st["contacts"]["oleana"]["xy"]==[17,9] and
       sum(x["source"]=="exit_shared_lift" for x in MATRIX.values())==2 and
       [x["ledger"] for x in MATRIX.values() if x["source"]=="exit_shared_lift"]==
          ["before_authorized_ascent","three_lift_rounds"],"shared door got duplicated or wrong gate order")
    out.mkdir();maps={}
    for key,row in ROWS.items():
        role,id,cap,stand,face,inland=row.values()
        body=raws[role];ts=roles[role]
        check_cell(body,ts,cap,stand,face)
        before=native.loads(body).attrs
        expected={"reception":set(),"shared_lift":{7651},"roof":{7652}}[role]
        ck(set(before["@events"])==expected and not before["@encounter_list"] and
           not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand,inland) for e in before["@events"].values()),
           "door overlaps an earlier actor/story contact")
        here,there=plane(body,ts,stand),plane(body,ts,inland)
        step,back=(1,8) if face==8 else (8,1)
        ck(here and there and all(not p[0]&step and p[2]!=10 for p in here) and
           all(not q[0]&back and q[2]!=10 for q in there),"no genuine dry landing")
        script=f"BlueGalarRoseTowerHeld.offer(:{key},self) if defined?(BlueGalarRoseTowerHeld)".encode("ascii")
        evt=pages.action(id,*cap,"GALAR_ROSE_TOWER_HELD_"+key.upper(),[
            pages.cmd(355,0,script),pages.cmd(0,0)])
        after=pages.mount_only_pages(body,{id:evt})
        m=native.loads(after).attrs
        ck(m["@events"]=={**before["@events"],id:evt} and all(v==m[k] for k,v in before.items() if k!="@events"),
           "source changed the approved stage beyond the new local page")
        (out/(role+".candidate.rxdata")).write_bytes(after)
        maps[role]={"source":sha(body),"candidate":sha(after),"old_event_ids":sorted(expected),
                    "held_event":id,"map_id":None}
    proof={"maps":maps,"contacts":ROWS,"named_links":MATRIX,"lift_platforms":1,
        "preserved_separate_motion_chapters":True,"actual_transfers":0,"native":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(proof))
    print("MAPID_GALAR_G06_ROSE_TOWER_SHARED_LIFT_HELD_SOURCE_OK roles=3 held_contacts=3 symbolic_links=4 live_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
