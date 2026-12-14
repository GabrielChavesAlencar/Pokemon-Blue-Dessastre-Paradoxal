"""Compose the signed Route 6 cast and terrain-10 habitat in scratch."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import dry_visual_actor

def sha(b):return sha256(b).hexdigest()

def stage(terrain,cast,seats,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "new hosted scratch only")
    c=json.loads((cast/"receipt.json").read_bytes())
    t=json.loads((terrain/"receipt.json").read_bytes())
    seat_bytes=seats.read_bytes()
    s=json.loads(seat_bytes)
    lab.need(c["schema"]=="mapid-galar-g04-route6-story-cast-scratch-v1" and
       t["schema"]=="mapid-galar-g04-route6-signed-land-habitat-v1" and
       c["seat_receipt_sha256"]==sha(seat_bytes) and
       t["map_reservation"]==s["reserved_id"]==7016 and c["art_placeholder"] and
       not (t["native"] or c["native"] or t["encounters_active"] or c["runtime_bound"]),
       "wrong compiled pair")
    out.mkdir()
    rows={}
    for band,hab in sorted(t["bands"].items()):
        prefix=f"R6-grass-{band}"
        original=(terrain/(prefix+".rxdata")).read_bytes()
        role_raw=(terrain/(prefix+"-role.rxdata")).read_bytes()
        atlas=(terrain/(prefix+"-atlas.png")).read_bytes()
        lab.need((sha(original),sha(role_raw),sha(atlas))==(hab["map_sha256"],hab["role_sha256"],hab["atlas_sha256"]),
          "changed signed terrain bands")
        m=lab.gon.loads(original)
        role=lab.gon.loads(role_raw)[1]
        lab.need(not (m.attrs["@events"] or m.attrs["@encounter_list"]),"unexpected active grass map")
        cast_band=c["bands"].get(band)
        native=original
        ids=[]
        if cast_band:
            cast_map=(cast/cast_band["file"]).read_bytes()
            lab.need(sha(cast_map)==cast_band["candidate_sha256"] and cast_band["assigned_game_map_id"] is None,
                     "changed signed cast")
            previous=lab.gon.loads(cast_map).attrs
            w,h=m.attrs["@width"],m.attrs["@height"]
            lab.need((previous["@width"],previous["@height"])==(w,h),"candidate band resized")
            contents=previous["@events"]
            ids=sorted(contents)
            lab.need(ids==cast_band["event_ids"],"unexpected event inventory")
            for key,eid in c["actor_ids"].items():
                if eid not in contents:continue
                a=contents[eid].attrs
                proof=s["contacts"][key]
                name="GALAR_R06_"+key.upper()
                x,y=a["@x"],a["@y"]
                off=proof["actor"][1]-y
                stand=(proof["stand"][0],proof["stand"][1]-off)
                lab.need(str(proof["band"])==band and x==proof["actor"][0] and a["@name"]==name.encode() and
                  dry_visual_actor(original,role,(x,y),stand,proof["facing"]),"terrain overlaps a signed actor approach")
            native=pages.mount_only_pages(original,contents)
            check=lab.gon.loads(native)
            lab.need(check.attrs["@events"]==contents,"round-trip changed the signed cast")
            check.attrs["@events"]={}
            lab.need(check==m,"combining changed unrelated role data")
        for suffix,content in ((".rxdata",native),("-role.rxdata",role_raw),("-atlas.png",atlas)):
            (out/(f"Route6-combined-{band}"+suffix)).write_bytes(content)
        rows[band]={"candidate_sha256":sha(native),"role_sha256":sha(role_raw),"atlas_sha256":sha(atlas),
                    "grass_cells":len(hab["cells"]),"event_ids":ids,"game_map_id":None}
    lab.need(sum(len(x["event_ids"]) for x in rows.values())==4 and
      sum(x["grass_cells"] for x in rows.values())==t["grass_cells"],"cast or grass was omitted")
    proof={"schema":"mapid-galar-g04-route6-grass-cast-combined-v1","bands":rows,"events":4,
      "grass_cells":t["grass_cells"],"placeholder_art":True,"encounters_mounted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_ROUTE6_GRASS_CAST_COMBINED_OK actors=4 native=false spawns=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
