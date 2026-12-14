"""Compile Route 6 story contacts on their exact staged bands, with inert guards."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import dry_visual_actor

SLUG="06-rota-06-v2"
IDS={"yell_one":7551,"yell_two":7552,"hop":7553,"opal":7554}

def sha(b):return sha256(b).hexdigest()

def stage(roads,seats,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "new isolated Route 6 output required")
    b=json.loads((roads/"receipt.json").read_bytes())
    r=json.loads(seats.read_bytes())
    lab.need(r["schema"]=="mapid-galar-g04-route6-story-contact-seats-v1" and
      r["reserved_id"]==7016 and set(r["contacts"])==set(IDS) and r["original_steps"]==97 and
      not (r["active_actors"] or r["mounted"] or r["native"] or b["native"] or b["warps"]),
      "authoring source is not sealed Route 6")
    d=b["rooms"][SLUG]
    rows={}
    for key,id_ in IDS.items():
        c=r["contacts"][key]
        band=c["band"]
        lo,hi=d["bands"][band-1]["range_y"]
        title=f"{SLUG}-band-{band}"
        raw=(roads/(title+".rxdata")).read_bytes()
        rb=(roads/(title+"-role.rxdata")).read_bytes()
        art=(roads/(title+"-atlas.png")).read_bytes()
        lab.need((sha(raw),sha(rb),sha(art))==(c["band_map_sha256"],c["role_sha256"],c["atlas_sha256"]) and
                  c["event_id"] is None and d["bands"][band-1]["map_id"] is None,
                  "story contact map, role or atlas changed")
        a=(c["actor"][0],c["actor"][1]-lo)
        stand=(c["stand"][0],c["stand"][1]-lo)
        role=lab.gon.loads(rb)[1]
        lab.need(dry_visual_actor(raw,role,a,stand,c["facing"]),"staged actor is not on the signed dry approach")
        ctx=rows.setdefault(band,{"raw":raw,"events":{}})
        lab.need(ctx["raw"]==raw,"two incompatible raw maps use one band")
        call=(f"BlueGalarRoute6Cast.act!(:{key},self) if defined?(BlueGalarRoute6Cast)").encode()
        event=pages.action(id_,*a,"GALAR_R06_"+key.upper(),[pages.cmd(355,0,call),pages.cmd(0,0)],
                           "trainer_BLUE_GALAR_R06_MARKER_QA")
        ctx["events"][id_]=event
    out.mkdir()
    result={}
    for band,ctx in sorted(rows.items()):
        out_map=pages.mount_only_pages(ctx["raw"],ctx["events"])
        test=lab.gon.loads(out_map)
        before=lab.gon.loads(ctx["raw"])
        for id_,expect in ctx["events"].items():
            lab.need(test.attrs["@events"].pop(id_)==expect,"new event changed on round-trip")
        lab.need(test==before,"actor insertion changed pre-existing routes or encounters")
        name=f"Route06-band-{band}.candidate.rxdata"
        (out/name).write_bytes(out_map)
        result[str(band)]={"file":name,"input_sha256":sha(ctx["raw"]),"candidate_sha256":sha(out_map),
           "event_ids":sorted(ctx["events"]),"assigned_game_map_id":None}
    marker=lab.visual.png(pages.standin_sprite())
    (out/"trainer_BLUE_GALAR_R06_MARKER_QA.png").write_bytes(marker)
    proof={"schema":"mapid-galar-g04-route6-story-cast-scratch-v1","bands":result,
      "actor_ids":IDS,"seat_receipt_sha256":sha(seats.read_bytes()),"art_placeholder":True,
      "markers_sha256":sha(marker),"runtime_bound":False,"encounters_mounted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_ROUTE6_STORY_CAST_SCRATCH_OK actors=4 no_warps=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
