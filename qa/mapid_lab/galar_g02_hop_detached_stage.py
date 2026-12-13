"""Bake a signed, dormant later-Hop page into scratch Motostoke, not the game."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_g01r_hop_standin as art
import galar_g02_r03_hop_page as hop
import galar_postwick_pilot as ctx
import galar_g02_sonia_native_pages as pages
from galar_g02_motostoke_city_layers import need
from galar_g02_six_map_bundle import check_cell
from galar_g03_first_mine_materialize import dry_visual_actor

SPRITE="trainer_BLUE_GALAR_HOP_QA"
def sha(data): return sha256(data).hexdigest()

def write(city,pins,out):
    need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
        not out.resolve().is_relative_to(pages.lab.gon.ROOT),"scratch only")
    body=(city/"city-candidate.rxdata").read_bytes()
    role_bytes=(city/"city-role.rxdata").read_bytes()
    receipt=json.loads(pins.read_bytes())
    empty=ctx.loads(body).attrs
    need(receipt["map"]==7002 and receipt["event"]==hop.EVENT and receipt["route3_exit_sealed"] is True
        and receipt["native"] is False and receipt["actor_mounted"] is False and not empty["@events"]
        and receipt["role_sha256"]==sha(role_bytes),"wrong signed Hop placement")
    contact={"actor":tuple(receipt["actor"]),"stand":tuple(receipt["stand"]),"face":receipt["face"],"sprite":SPRITE}
    eid,actor=hop.page(pages=pages,check=need,probe=check_cell,actor_probe=dry_visual_actor,
        city=body,role=ctx.loads(role_bytes)[1],certified_city=receipt["map_sha256"],contact=contact)
    action=actor.attrs["@pages"][0]
    action.attrs["@condition"].attrs["@self_switch_valid"]=True
    action.attrs["@graphic"].attrs["@direction"]={2:8,4:6,6:4,8:2}[contact["face"]]
    action.attrs["@list"].insert(-1,pages.cmd(355,0,
        b"BlueGalarR03HopPresence.refresh! if defined?(BlueGalarR03HopPresence)"))
    none=pages.action(eid,*contact["actor"],"GALAR_CEREMONY_R03_HOP",[pages.cmd(0,0)])
    asleep=none.attrs["@pages"][0]
    asleep.attrs["@through"]=True
    actor.attrs["@pages"]=[asleep,action]
    marked=pages.mount_only_pages(body,{eid:actor})
    compiled=ctx.loads(marked).attrs["@events"]
    actual=compiled[eid].attrs["@pages"]
    need(set(compiled)=={eid} and len(actual)==2 and actual[0].attrs["@through"] is True
        and actual[0].attrs["@graphic"].attrs["@character_name"]==b""
        and actual[1].attrs["@through"] is False and actual[1].attrs["@trigger"]==0
        and actual[1].attrs["@condition"].attrs["@self_switch_valid"] is True,
        "native Hop page may appear too early or leak an event")
    char,portrait=art.render()
    out.mkdir()
    (out/"city-with-dormant-hop.rxdata").write_bytes(marked)
    (out/(SPRITE+".png")).write_bytes(char)
    (out/"BLUE_GALAR_HOP_QA.png").write_bytes(portrait)
    proof={"map":7002,"event":eid,"page_source":sha(marked),"base":sha(body),"character_sha256":sha(char),
        "portrait_sha256":sha(portrait),"contact":contact,"art":"original QA stand-in",
        "requires_live_ceremony":True,"native":False,"installer":False,"route3_edge_open":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_HOP_DETACHED_NATIVE_PAGE_OK actor=7344 pages=2 dormant=true native=false installer=false")

if __name__=="__main__":
    write(*map(Path,sys.argv[1:]))
