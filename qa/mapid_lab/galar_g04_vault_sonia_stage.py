"""Stage Sonia's Action at the approved Vault tapestries without opening the door."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import dry_visual_actor

ROOM="16-hammerlocke-vault-tapecarias-v1"
MID=7034
ACTOR=(17,6)
STAND=(17,7)
SOUTH=(17,19)
ID=7542
SPRITE="trainer_BLUE_GALAR_SONIA_QA"

def sha(b):return sha256(b).hexdigest()

def stage(interiors,out):
    root=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==root and not out.exists(),
             "new hosted scratch only")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    reserve=registry["galar:swsh:hammerlocke_vault"]
    lab.need((reserve["id"],reserve["owner"],reserve["state"])==(MID,"galar","reserved"),
             "wrong Vault reservation")
    rec=json.loads((interiors/"receipt.json").read_bytes())
    row=rec["rooms"][ROOM]
    body=(interiors/(ROOM+".rxdata")).read_bytes()
    role_bytes=(interiors/(ROOM+"-role.rxdata")).read_bytes()
    atlas=(interiors/(ROOM+"-atlas.png")).read_bytes()
    lab.need(sha(body)==row["map_hash"] and row["mapid"] is None and not (row["events"] or row["warps"] or rec["native"] or rec["installer"]),
             "Vault is not the signed sealed room")
    source=lab.gon.loads(body)
    role=lab.gon.loads(role_bytes)[1]
    lab.need((source.attrs["@width"],source.attrs["@height"])==(34,20) and
             dry_visual_actor(body,role,ACTOR,STAND,8),"Sonia's signed approach is not dry")
    command=(b"BlueGalarHammerlockeVaultCast.sonia!(self) if defined?(BlueGalarHammerlockeVaultCast)")
    e=pages.action(ID,*ACTOR,"GALAR_VAULT_SONIA_TAPESTRIES",
                    [pages.cmd(355,0,command),pages.cmd(0,0)],SPRITE)
    candidate=pages.mount_only_pages(body,{ID:e})
    test=lab.gon.loads(candidate)
    got=test.attrs["@events"].pop(ID)
    lab.need(test==source and got==e and all(x.attrs["@code"]!=201 for x in e.attrs["@pages"][0].attrs["@list"]),
             "Vault page altered geometry or opened a transfer")
    sheet=lab.visual.png(pages.standin_sprite())
    out.mkdir()
    (out/"VaultSonia.candidate.rxdata").write_bytes(candidate)
    (out/(SPRITE+".png")).write_bytes(sheet)
    ev={"schema":"mapid-galar-g04-vault-sonia-cast-scratch-v1","reserved_id":MID,
        "event_id_scratch":ID,"actor":ACTOR,"approach":STAND,"facing":8,"south_visual_only":SOUTH,
        "map_sha256":sha(candidate),"role_sha256":sha(role_bytes),"atlas_sha256":sha(atlas),
        "scratch_sprite_sha256":sha(sheet),"leave_mounted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(ev,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_VAULT_SONIA_PAGE_SCRATCH_OK actors=1 warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
