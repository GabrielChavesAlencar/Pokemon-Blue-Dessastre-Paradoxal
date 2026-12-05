"""Dry cross-check of authored Factory entrance/returns and the separate east gate.

No byte-write, image mount, runtime binding, map reservation or playability claim.
"""
import argparse
from hashlib import sha256
from inspect import signature
import json
from pathlib import Path
import subprocess
import sys

AUTHOR = "20205a1ef79766b783b72add9989741ad46c3888"
PHYSICAL_RECIPE = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
PLAZA, YARD, FLOOR, OFFICE, EAST = ("LAVERRE_CENTRO","FABRICA_POKEBOLAS_PATIO",
    "FABRICA_POKEBOLAS_PRODUCAO","FABRICA_POKEBOLAS_COMANDO","R15")
IDS = {PLAZA:5074,YARD:5050,FLOOR:5051,OFFICE:5049,EAST:5124}
PORTS = [
    (PLAZA,YARD,5,(21,0),(21,1),"factory"),
    (YARD,PLAZA,2,(14,19),(14,18),None),
    (YARD,FLOOR,1,(14,9),(14,10),"factory"),
    (FLOOR,YARD,2,(15,20),(15,19),None),
    (FLOOR,OFFICE,1,(15,0),(15,1),"office"),
    (OFFICE,FLOOR,1,(12,14),(12,13),None),
    (PLAZA,EAST,6,(34,13),(33,13),"east"),
]
CONTACTS = [(3402,(7,6),"FLARE_CELOSIA","battle(:celosia)"),
            (3403,(17,6),"FLARE_BRYONY","battle(:bryony)"),
            (3404,(12,4),"PRESIDENCIA","president")]


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args], text=True).strip()


def dry(roots):
    author, recipe = map(lambda p: p.resolve(strict=True),roots)
    need(git(author,"rev-parse","HEAD")==AUTHOR and git(recipe,"rev-parse","HEAD")==PHYSICAL_RECIPE,
         "unverified sources")
    sys.path[:0]=[str(author/"scripts/regions"),str(author)]
    import kalos_opening_bundle as builder
    from build_johto_events import event_page
    need(Path(builder.__file__).resolve().is_relative_to(author),"module outside authored source")
    layouts=builder.opening_layouts(**dict.fromkeys(signature(builder.opening_layouts).parameters,True))
    candidate=json.loads((recipe/"qa/mapid_lab/kalos_lab_candidate.json").read_bytes())
    reg=json.loads((recipe/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    records={x["symbol"]:x for x in candidate["maps"]}
    need(candidate["source"]==AUTHOR and len(records)==165,"candidate scope changed")
    for name,id_ in IDS.items():
        doc=records[name]
        rows=layouts[name]["local_tile_slots"]
        geo=sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()
        entry=reg[doc["key"]]
        need(doc["id"]==id_ and not doc["opening"] and
             (doc["width"],doc["height"],doc["palette_role"],doc["geometry_sha256"])==
             (len(rows[0]),len(rows),str(layouts[name]["kanto_map_role"]),geo) and
             (entry["owner"],entry["id"],entry["state"],entry["evidence"])==
             ("kalos",id_,"reserved","klr01:authored:"+geo),"map scope or authored geometry drift")
    factory=builder.ball_factory
    need(factory.EDGES==((PLAZA,YARD),(YARD,FLOOR),(FLOOR,OFFICE)) and
         factory.ACTIONS[OFFICE][-3:]==tuple(CONTACTS),"authored Factory edges or contacts drifted")
    for source,target,n,step,stand,behavior in PORTS:
        ports=layouts[source]["links"]
        row=ports[target]
        event_id=row.get("event",sorted(ports).index(target)+1)
        need((event_id,tuple(row["trigger"]),tuple(row["standing"]))==(n,step,stand),
             f"authored event/approach differs: {source}→{target}")
        back=layouts[target]["links"][source]
        arrive=back["standing"]
        face=builder.ARRIVAL_DIRECTION[tuple(a-b for a,b in zip(arrive,back["trigger"]))]
        page=event_page(warp=(IDS[target],*arrive),touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4]=face
        if behavior=="east":
            need((source,target) in builder.autumn_routes.GATED,"east gate does not require restoration")
            builder.autumn_routes.gate(page)
            predicate=b"BlueKalosAutumnRoutes.open?"
        elif behavior:
            need(factory.GATES[(source,target)][0]==behavior,"wrong Factory predicate")
            factory.gate(page,behavior)
            predicate=f"BlueKalosBallFactory.{behavior}_open?".encode()
        else:
            need((source,target) not in factory.GATES and (source,target) not in builder.autumn_routes.GATED,
                 "a Factory return has become conditional")
        cmds=[tuple(c.attrs[p] for p in ("@code","@indent","@parameters")) for c in page.attrs["@list"]]
        wanted=[0,IDS[target],*arrive,face,0]
        if behavior:
            need([x[0] for x in cmds]==[111,201,0,411,355,0,412,0] and
                 cmds[:2]==[(111,0,[12,predicate]),(201,1,wanted)],"gate target or branch changed")
        else:
            need(cmds==[(201,0,wanted),(0,0,[])],"return is no longer a direct unguarded transfer")
        need(page.attrs["@trigger"]==1,"expected player-touch portal")
    print("KALOS_FACTORY_HANDOFF_AUTHORED_GATES_OK owners=5 opening_installed=0 forward=3 returns=3 east_gated=1 contacts=3 exported=0")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources",type=Path,nargs=2)
    dry(p.parse_args().sources)
