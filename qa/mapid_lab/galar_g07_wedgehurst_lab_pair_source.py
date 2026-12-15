"""Stage the G07 Wedgehurst double-battle scene, retaining the G02 Sonia/lab door."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as sonia
from galar_g02_south_delta import load_checked

N=7024
ID=7684
NAME="GALAR_G07_LAB_PAIR"
AT=(11,8)
STAND=(11,9)
FACE=8
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()

def stage(exterior,interior,seed,out):
    scratch=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==scratch and seed.resolve().parent==scratch and
       not out.exists() and not out.is_symlink(),"private hosted scratch only")
    pre=scratch/"g07-lab-original-pair"
    sonia.stage(exterior,interior,seed,pre)
    r=json.loads((pre/"receipt.json").read_bytes())
    ck(r["maps"]==[7001,N] and r["event_ids"]["lab"]==[7242,7281] and
       not (r["native_game"] or r["authenticated_runtime"] or r["installer"]),"unexpected G02 source context")
    raw=load_checked(pre,"Map7024.candidate.rxdata",r["map_candidate_sha256"][str(N)])
    m,img=lab.verified_interior(interior,lab.LAB_PIN)
    coord=lambda p: img.getpixel((p[0]*32+16,p[1]*32+16))[:3]
    ck(coord(AT)==(224,229,221) and coord(STAND)==(198,201,197) and
       all(m["visual_rows"][y][x]=="." for x,y in (AT,STAND)),"signed free aisle changed")
    fixture=json.loads((pre/"laboratory"/"fixture-input.json").read_bytes())
    cells={tuple(p) for p in fixture["lab_dry"]};mask=fixture["lab_masks"]
    old_sonia,sonia_stand=lab.SONIA
    before=lab.distances(lab.LAB_DOOR[1],cells-{old_sonia})
    after=lab.distances(lab.LAB_DOOR[1],cells-{old_sonia,AT})
    ck(AT in cells and STAND in after and after.get(sonia_stand)==before.get(sonia_stand) and
       before.keys()-after.keys()=={AT} and not (mask[STAND[1]][STAND[0]]&8 or mask[AT[1]][AT[0]]&1),
       "candidate occupies Sonia or a useful aisle")
    base=lab.gon.loads(raw).attrs
    old=base["@events"]
    ck(set(old)=={7242,7281} and not base["@encounter_list"],"preimage differs from the G02 authored candidate")
    cmd=b"BlueGalarWedgehurstPostgame.offer(self) if defined?(BlueGalarWedgehurstPostgame)"
    e=sonia.action(ID,*AT,NAME,[sonia.cmd(355,0,cmd),sonia.cmd(0,0)])
    new=sonia.mount_only_pages(raw,{ID:e})
    got=lab.gon.loads(new).attrs
    ck(got["@events"]=={**old,ID:e} and all(v==got[k] for k,v in base.items() if k!="@events"),
       "did not preserve the exact pre-existing lab exit, Sonia or signed mask")
    out.mkdir()
    (out/"g07-lab-held.candidate.rxdata").write_bytes(new)
    (out/"receipt.json").write_text(json.dumps({"role":"wedgehurst_two_brothers","reserved_map_id":N,
      "installed_map_id":None,"native":False,"installer":False,"active_scene":False,
      "art":lab.LAB_PIN[2],"before":sha(raw),"after":sha(new),"at":AT,"stand":STAND,"face":FACE,
      "event":ID,"event_name":NAME,"preserved_events":sorted(old),"origin_entry_preserved":r["event_ids"]["town"],
      "new_transfers":0,"battle_ally":"native_hop","contact_walk_steps":after[STAND]},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G07_WEDGEHURST_LAB_PAIR_SOURCE_OK maps_changed=1 previous_actions=2 held_actions=1 new_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
