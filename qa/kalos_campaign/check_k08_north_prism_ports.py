"""Exact authored K08/K09 seam, dry source inspection. No runtime/maps/save output."""
from hashlib import sha256
from inspect import signature
import json
from pathlib import Path
import subprocess
import sys

AUTHOR = "20205a1ef79766b783b72add9989741ad46c3888"
CATALOGUE = "b6315916340adb316231dd5329596bcc50d4bfe5"
GENERATOR_BLOBS = {
    "kalos_opening_bundle.py":"89d2fc3876e7343925d0f502676122ecf57e8ff7",
    "kalos_lumiose_north.py":"7c8be5cb4518a71483ddd8e5f21993884672f2b7",
    "kalos_prism_tower.py":"fb9ef700e8c494b058972bc85eab38cad8ee3c49",
    "kalos_laverre_trail.py":"c764a32ba9daaae4a223825ea979f23b74e67c96",
}

SOUTH = "LUMIOSE_SUL"
R13 = "R13_SUL"
NORTH = "LUMIOSE_NORTE"
FOYER = "TORRE_PRISMA_ENTRADA"
QUIZ = "TORRE_PRISMA_QUIZ"
ARENA = "TORRE_PRISMA_ARENA"
R14 = "R14"
IDS = {SOUTH:5099,R13:5122,NORTH:5097,FOYER:5154,QUIZ:5155,ARENA:5153,R14:5123}
# source, destination, authored native page id, trigger, standing, gate
LEGS = (
    (R13,NORTH,3,(27,22),(27,21),"north"),
    (NORTH,R13,1,(4,0),(4,1),None),
    (SOUTH,NORTH,4,(21,0),(21,1),"north"),
    (NORTH,SOUTH,2,(21,28),(21,27),None),
    (NORTH,FOYER,4,(18,8),(18,9),"entry"),
    (FOYER,NORTH,1,(9,14),(9,13),None),
    (FOYER,QUIZ,2,(9,4),(9,5),"entry"),
    (QUIZ,FOYER,1,(14,24),(14,23),None),
    (QUIZ,ARENA,2,(15,2),(15,3),"arena"),
    (ARENA,QUIZ,1,(10,16),(10,15),None),
    (NORTH,R14,5,(25,0),(25,1),"r14"),
    (R14,NORTH,2,(17,28),(17,27),None),
)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def git(root, *args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()


def verify_recipe_sources(root):
    # No cherrypick, newer generated room or silent port authoring.
    for name,digest in GENERATOR_BLOBS.items():
        need(git(root,"hash-object","--no-filters",f"scripts/regions/{name}")==digest,
             "unexpected layout generator bytes: "+name)


def main(root, parent):
    root, parent = root.resolve(strict=True), parent.resolve(strict=True)
    need(git(parent,"rev-parse","HEAD")==CATALOGUE,"wrong frozen registry checkout")
    verify_recipe_sources(root)
    import kalos_opening_bundle as builder
    from build_johto_events import event_page
    need(Path(builder.__file__).resolve().is_relative_to(root),"wrong authored builder")
    flags=tuple(signature(builder.opening_layouts).parameters)
    layouts=builder.opening_layouts(**dict.fromkeys(flags,True))
    base=parent/"qa"/"mapid_lab"
    cat=json.loads((base/"kalos_lab_candidate.json").read_bytes())
    reg=json.loads((base/"extended_registry.json").read_bytes())["maps"]
    names={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==AUTHOR and len(names)==165,"unexpected geometry lineage")
    for area,mid in IDS.items():
        view=layouts[area]
        m=names[area]
        tiles=view["local_tile_slots"]
        geometry=sha256(json.dumps(tiles,separators=(",",":")).encode()).hexdigest()
        r=reg[m["key"]]
        need((r["id"],r["owner"],r["state"],r["evidence"])==
             (mid,"kalos","reserved","klr01:authored:"+geometry) and
             (m["id"],m["width"],m["height"],m["palette_role"],m["geometry_sha256"],m["opening"])==
             (mid,len(tiles[0]),len(tiles),str(view["kanto_map_role"]),geometry,False),
             "wrong Kalos ownership/geometry: "+area)
    city = builder.lumiose_north
    tower = builder.prism_tower
    trail = builder.laverre_trail
    need(set(city.GATED)=={(R13,NORTH),(SOUTH,NORTH)} and
         {scope:rule[0] for scope,rule in tower.GATES.items()}==
         {(NORTH,FOYER):"entry",(FOYER,QUIZ):"entry",(QUIZ,ARENA):"arena"} and trail.GATE==(NORTH,R14),
         "wrong authored blackout/Prism/local badge gates")
    need(all(land not in layouts[street]["links"] for street in (R13,SOUTH)
             for land in (FOYER,QUIZ,ARENA,R14)) and ARENA not in layouts[NORTH]["links"],
         "a road can bypass North, local Voltage or the quiz")
    catalog={(src,dst):(n,t,s,g) for src,dst,n,t,s,g in LEGS}
    need(len(catalog)==12,"linked table is not reciprocal")
    for (src,dst),(number,step,stand,gate) in catalog.items():
        links=layouts[src]["links"]
        row=links[dst]
        numbers={side:record.get("event",i) for i,(side,record) in enumerate(sorted(links.items()),1)}
        need(len(set(numbers.values()))==len(numbers) and
             (numbers[dst],tuple(row["trigger"]),tuple(row["standing"]))==(number,step,stand),
             f"wrong authored door or duplicate slot: {src} → {dst}")
        _,other_trigger,arrival,_=catalog[dst,src]
        direction=builder.ARRIVAL_DIRECTION[tuple(a-b for a,b in zip(arrival,other_trigger))]
        page=event_page(warp=(IDS[dst],*arrival),touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4]=direction
        if gate=="north":
            city.gate(page)
            predicate=b"BlueKalosLumioseNorth.north_open?"
            reject=b"BlueKalosLumioseNorth.blackout"
        elif gate in ("entry","arena"):
            tower.gate(page,gate)
            predicate=f"BlueKalosPrismTower.{gate}_open?".encode()
            reject=f"BlueKalosPrismTower.{gate}_blocked".encode()
        elif gate=="r14":
            trail.gate(page)
            predicate=b"BlueKalosLaverreTrail.route_open?"
            reject=b"BlueKalosLaverreTrail.route_blocked"
        native=[(x.attrs["@code"],x.attrs["@indent"],x.attrs["@parameters"]) for x in page.attrs["@list"]]
        transfer=[0,IDS[dst],*arrival,direction,0]
        if gate:
            need(native==[(111,0,[12,predicate]),(201,1,transfer),(0,1,[]),(411,0,[]),
                          (355,1,[reject]),(0,1,[]),(412,0,[]),(0,0,[])],
                 "expected one authorized transfer only in positive branch")
        else:
            need((src,dst) not in city.GATED and (src,dst) not in tower.GATES and (src,dst)!=trail.GATE and
                 native==[(201,0,transfer),(0,0,[])],"return accidentally acquired a progression requirement")
        need(page.attrs["@trigger"]==1,"original page no longer player touch")
    print("KALOS_K08_NORTH_PRISM_AUTHORED_SOURCE_OK maps=7 gated_forward=6 direct_return=6 blackout=2 quiz=1 voltage=1 no_skip=1 native=0 exported=0")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:3]))
