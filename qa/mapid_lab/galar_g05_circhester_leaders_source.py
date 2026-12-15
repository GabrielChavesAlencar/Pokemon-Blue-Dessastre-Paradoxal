"""Combine each signed Circhester gym leader with the later unchanged outbreak."""
import hashlib,json,os,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g05_circhester_rooms as cir
import galar_g07_second_outbreak_arenas_source as second
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g02_south_delta import load_checked

AT,STAND=(17,10),(17,11)
IDS={"sword":7697,"shield":7698}

def stage(art,seed,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and
             not out.exists() and not out.is_symlink(), "fresh hosted scratch only")
    old=root/"g05-circhester-combined-prior"
    second.stage(art,seed,old)
    before=json.loads((old/"receipt.json").read_bytes())
    rooms=root/"g07-second-circhester-original"
    original=json.loads((rooms/"receipt.json").read_bytes())["rooms"]
    lab.need(before["source_rooms"]==3 and not before["native"] and not before["installer"] and
             not before["active_transfers"] and not before["live_actors"],"the predecessor must be held")
    out.mkdir()
    receipts={}
    for edition,leader in (("sword","Gordie"),("shield","Melony")):
        key="circhester_"+edition
        slug=second.ROWS[key][0]
        r=before["second_wave"][key]
        ro=original[slug]
        body=load_checked(old,key+".candidate.rxdata",r["held_room_candidate"])
        role_bytes=load_checked(rooms,slug+"-role.rxdata",ro["role_sha256"])
        atlas_bytes=load_checked(rooms,slug+"-atlas.png",ro["atlas_sha256"])
        role=lab.gon.loads(role_bytes)[1]
        prior=lab.gon.loads(body).attrs
        events=prior["@events"]
        dry,start,anchors,caps=cir.geometry(slug)
        dist0=lab.distances(start,dry-{second.AT})
        dist=lab.distances(start,dry-{second.AT,AT})
        lab.need(r["installed_map_id"] is None and ro["map_id"] is None and not prior["@encounter_list"] and
                 r["reserved_leader"]==list(AT) and sorted(events)==[r["event"]] and
                 dist0.keys()-dist.keys()=={AT} and dist[STAND]==8 and dist[second.STAND]==6 and
                 not set(caps)&dist.keys() and dry_visual_actor(body,role,AT,STAND,8),
                 "original variant or later safe passage has changed")
        n=IDS[edition]
        name="GALAR_G05_CIRCHESTER_"+edition.upper()+"_LEADER"
        cmd=f"BlueGalarCirchesterLeaders.offer(:{edition},self) if defined?(BlueGalarCirchesterLeaders)".encode("ascii")
        e=pages.action(n,*AT,name,[pages.cmd(355,0,cmd),pages.cmd(0,0)])
        new=pages.mount_only_pages(body,{n:e})
        attrs=lab.gon.loads(new).attrs
        lab.need(attrs["@events"]=={**events,n:e} and all(v==attrs[k] for k,v in prior.items() if k!="@events"),
                 "must preserve the complete old outbreak page and all collision/meta")
        (out/(key+".candidate.rxdata")).write_bytes(new)
        (out/(key+"-role.rxdata")).write_bytes(role_bytes)
        (out/(key+"-atlas.png")).write_bytes(atlas_bytes)
        receipts[edition]={"leader":leader,"event":n,"map_id":None,"actor":AT,"stand":STAND,"face":8,
            "boards":{"arena":ro["art_sha256"],"course":original[f"19-circhester-estadio-missao-{edition}-v1"]["art_sha256"]},
            "candidate":hashlib.sha256(new).hexdigest(),"preimage":r["held_room_candidate"],
            "held_outbreak":r["event"],"outbreak_species":r["species_by_edition"][edition],
            "unchanged_role":ro["role_sha256"],"unchanged_atlas":ro["atlas_sha256"],"sealed":caps}
    lab.need(receipts["sword"]["unchanged_atlas"]!=receipts["shield"]["unchanged_atlas"],"editions may not share art")
    (out/"receipt.json").write_text(json.dumps({"editions":receipts,"native":False,"installer":False,
          "active_transfers":0,"active_battles":0,"trap_paths_unchanged":True},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G05_CIRCHESTER_LEADERS_SOURCE_OK editions=2 held_leaders=2 preserved_outbreaks=2 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
