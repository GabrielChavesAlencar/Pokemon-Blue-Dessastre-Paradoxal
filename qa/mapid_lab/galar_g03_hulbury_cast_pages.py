"""Stage Hulbury's two story Actions, with scratch graphics pending final art."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image, ImageDraw

import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import dry_visual_actor

IDS={"nessa_lighthouse":7521,"hop_after_nessa":7522}
ART={"nessa_lighthouse":"trainer_BLUE_GALAR_NESSA_QA","hop_after_nessa":"trainer_BLUE_GALAR_HOP_QA"}

def digest(data):return sha256(data).hexdigest()

def nessa_scratch_sprite():
    """Original 4x4 engineering marker, not an authentic or final Nessa sprite."""
    sheet=Image.new("RGBA",(128,128))
    for direction in range(4):
        for step in range(4):
            p=Image.new("RGBA",(32,32))
            d=ImageDraw.Draw(p)
            phase=step%2
            d.rounded_rectangle((6,3,25,19),radius=4,fill="#162d4a")
            d.rectangle((10,6,13,17),fill="#26a9ab")
            if direction!=3:
                d.rectangle((12,8,22,16),fill="#a95d42")
                d.point((18 if direction!=1 else 13,12),fill="#171d25")
            d.rectangle((11,18,21,25),fill="#dce6ea")
            d.rectangle((13,18,18,24),fill="#2877ae")
            d.rectangle((12,25-phase,15,30-phase),fill="#14243e")
            d.rectangle((18,24+phase,21,29+phase),fill="#14243e")
            sheet.alpha_composite(p,(step*32,direction*32))
    b=io.BytesIO()
    sheet.save(b,format="PNG")
    return b.getvalue()

def stage(route,town,pair,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and
      out.parent.resolve()==tmp and not out.resolve().is_relative_to(lab.gon.ROOT),"scratch output only")
    s=json.loads((pair/"receipt.json").read_bytes())
    b=(town/"story-contact-blueprint.json").read_bytes()
    staging=json.loads(b)
    base=json.loads((town/"receipt.json").read_bytes())
    pic=(town/"QA_Galar03_Hulbury.png").read_bytes()
    current=(pair/"Map7004-west-action.candidate.rxdata").read_bytes()
    role_bytes=(town/"HulburyRole.rxdata").read_bytes()
    lab.need(s["western_return_compiled"] and digest(current)==s["hulbury_candidate_sha256"] and
      s["hulbury_sha256"]==base["map_sha256"]==staging["map_sha256"] and
      digest(b)==base["story_contact_blueprint_sha256"] and
      digest(role_bytes)==base["role_sha256"] and digest(pic)==base["atlas_sha256"] and
      not (s["mounted"] or s["native"] or s["installer"] or s["restaurant_open"]),"wrong signed reciprocal town")
    role=lab.gon.loads(role_bytes)[1]
    old=lab.gon.loads(current)
    lab.need(sorted(old.attrs["@events"])==[7520] and not old.attrs["@encounter_list"],"western Action not exact")
    consume={}
    for key,eid in IDS.items():
        contact=staging["contacts"][key]
        pos,stand,face=contact["actor"],contact["stand"],contact["facing"]
        lab.need(contact["event_id"] is None and contact["action_active"] is False and
          dry_visual_actor(current,role,tuple(pos),tuple(stand),face),"NPC overlaps collision or another role")
        call=(f"BlueGalarHulburyNativeContacts.interact!(:{key},self) "
              "if defined?(BlueGalarHulburyNativeContacts)").encode()
        consume[eid]=pages.action(eid,*pos,contact["event_name"],
          [pages.cmd(355,0,call),pages.cmd(0,0)],ART[key])
    candidate=pages.mount_only_pages(current,consume)
    checked=lab.gon.loads(candidate)
    for id in IDS.values():
        c=checked.attrs["@events"].pop(id)
        lab.need(c==consume[id],"exact actor template differs after compilation")
    lab.need(checked==old and len(set(IDS.values()))==2,"contacts changed west Action or geometry")
    hop=(route/"Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png").read_bytes()
    r=json.loads((route/"receipt.json").read_bytes())
    lab.need(digest(hop)==r["candidate_files"]["Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png"],
      "wrong scratch Hop revision")
    sfx={ART["nessa_lighthouse"]:nessa_scratch_sprite(),ART["hop_after_nessa"]:hop}
    out.mkdir()
    for name,sheet in sfx.items():
        (out/(name+".png")).write_bytes(sheet)
    (out/"Map7004-story-contact.candidate.rxdata").write_bytes(candidate)
    contact_pin_base=staging["map_sha256"]
    staging["map_sha256"]=digest(candidate)
    new=(json.dumps(staging,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
    (out/"story-contact-bound-candidate.json").write_bytes(new)
    proof={"schema":"mapid-galar-g03-hulbury-cast-scratch-v1","map":7004,"actor_ids":IDS,
      "source_approved_plane_sha256":contact_pin_base,"west_action_map_sha256":digest(current),
      "candidate_map_sha256":digest(candidate),"story_contact_candidate_sha256":digest(new),
      "graphics_scratch":{k:digest(v) for k,v in sfx.items()},"placeholder_nessa":True,
      "dry_path_unchanged":True,"restaurant_open":False,"mount_permitted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_HULBURY_NPC_PAGES_SCRATCH_OK actors=2 western_action_preserved=true placeholder=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
