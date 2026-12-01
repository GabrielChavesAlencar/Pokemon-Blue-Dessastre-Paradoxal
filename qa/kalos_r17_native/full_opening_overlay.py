"""Stage an eleven-map Windows QA campaign slice; no production MapIDs or installer."""
from __future__ import annotations

import csv
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys

from dry_overlay import BASE_INDEX, digest, need
from kalos_opening_bundle import (
    EDGES, EVENT_CLASSES, LABELS, MARKERS, bind_story, event_page, grass_layout, loads, native_map,
    opening_layouts, ports_for, route2_gate, ruby, serialize,
)
from opening_corridor_overlay import DIRS, direction, path
from qa.kalos_opening.mixed_donor_compat import native_role, read

# Same conservative exclusions as the authenticated mixed-snapshot alias QA:
# no higher protected ranges or private fixture 297-299. Also exclude the
# Kanto Celadon baseline hold, even on exact copies where any file is absent.
EXCLUDED = frozenset(range(442, 1000)) | frozenset(range(276, 280)) | {297, 298, 299}
FLOW = (
    ("T", "TERREO"), ("A", 101), ("T", "VANIVILLE"), ("T", "R01"), ("T", "AQUACORDE"),
    ("A", 101), ("D", "R02"),
    ("T", "R01"), ("T", "VANIVILLE"), ("T", "TERREO"), ("A", 101),
    ("T", "VANIVILLE"), ("T", "R01"), ("T", "AQUACORDE"),
    ("T", "R02"), ("T", "FLORESTA"), ("T", "R03"), ("T", "SANTALUNE"),
    ("T", "CENTRO"), ("H", 101), ("T", "SANTALUNE"), ("T", "GINASIO"),
    ("T", "SANTALUNE"), ("C", None),
)
FIELDS = {"W":4,"T":9,"D":5,"A":5,"H":5,"C":3}
FOUNDATION = "KALOS_OPENING_11_NATIVE_OK:STARTER_LETTER_CENTER_GYM_CONNECTED"
MAPFILE = re.compile(r"map([0-9]+)[.]rxdata\Z", re.I)


def aliases(occupied, leaves):
    need(all(type(i) is int and i>0 for i in occupied), "Invalid pinned MapInfo key")
    occupied=set(occupied)
    on_disk={int(m[1]) for p in leaves if (m:=MAPFILE.fullmatch(p))}
    # Do not reinterpret missing MapInfos or orphaned files as vacant.
    need(occupied<=on_disk,"Indexed map file missing from pinned game")
    vacant=sorted(set(range(1,442))-EXCLUDED-occupied-on_disk)
    need(len(vacant)>=len(LABELS),"Not enough temporary aliases in this pinned isolated base")
    return dict(zip(sorted(LABELS),vacant[:len(LABELS)],strict=True))


def payload(layout, sheets, ids, marker):
    need(set(layout)==set(ids)==set(LABELS) and len(set(ids.values()))==11,
         "Expected all eleven existing authored symbols")
    maps, ports, lands, npcs = {}, {}, {}, {}
    for key,spec in layout.items():
        role=spec["kanto_map_role"]
        sheet=sheets[role]
        if key in ("R02","FLORESTA","R03"):
            spec,sheet,_=grass_layout(key,spec,sheet)
        world,land=native_map(spec,sheet)
        ls=ports_for(key,layout,land)
        portals=world.attrs["@events"]
        for row in ls:
            dest=row["target"]
            page=event_page(warp=(ids[dest],*row["arrival"]), touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=row["arrival_direction"]
            if (key,dest)==("AQUACORDE","R02"):
                route2_gate(page)
            eid=row["event"]
            x,y=row["trigger"]
            portals[eid]=ruby("RPG::Event",id=eid,x=x,y=y,name=b"Kalos QA passage",pages=[page])
            ports[key,dest]=row
        story=bind_story(world,key,land,ls,marker)
        npcs[key]={row["event"]:tuple(row["tile"]) for row in story}
        lands[key]=land-{tuple(row["trigger"]) for row in ls}-set(npcs[key].values())
        maps[key]=world
    need(set(ports)==set(EDGES)|{(b,a) for a,b in EDGES},"Wrong reciprocal authored graph")

    area,at="QUARTO",tuple(layout["QUARTO"]["new_game_spawn"])
    need(at==(2,1),"Canonical bedroom spawn changed")
    start=(ids[area],*at)
    itinerary=[]
    seen={area}
    sequence=[area]
    def walk(end):
        nonlocal at
        for (x,y),d in path(at,end,lands[area]):
            itinerary.append(("W",ids[area],x,y,d))
        at=end

    for action,target in FLOW:
        if action in ("T","D"):
            row=ports[area,target]
            walk(tuple(row["standing"]))
            d=direction(at,tuple(row["trigger"]))
            itinerary.append((action,ids[area],*at,row["event"],d,*(
              (ids[target],*row["arrival"],row["arrival_direction"]) if action=="T" else ())))
            if action=="T":
                area,at=target,tuple(row["arrival"])
                seen.add(area)
                sequence.append(area)
            else:
                # A denied touch may either leave the player on the previous
                # tile or move onto the event tile. Runtime checks the
                # measured position and returns one physical step if needed.
                continue
        elif action in ("A","H"):
            p=npcs[area][target]
            options=[]
            for dx,dy in DIRS:
                near=p[0]+dx,p[1]+dy
                if near in lands[area]:
                    try:
                        steps=path(at,near,lands[area])
                    except ValueError:
                        continue
                    options.append((len(steps),near))
            need(bool(options),"Authored NPC requires unreachable approach")
            _,near=min(options)
            walk(near)
            itinerary.append((action,ids[area],*at,target,direction(at,p)))
        else:
            itinerary.append((action,ids[area],*at))
    need(seen==set(LABELS) and area=="SANTALUNE","Wrong runtime coverage target")
    counts={op:sum(row[0]==op for row in itinerary) for op in FIELDS}
    need(counts["T"]==18 and counts["A"]==3 and counts["H"]==counts["D"]==counts["C"]==1
         and counts["W"]>200 and all(len(row)-1==FIELDS[row[0]] for row in itinerary),
         "Unexpected unified route scope")
    itinerary_file=StringIO(newline="")
    csv.writer(itinerary_file, lineterminator="\n").writerows(itinerary)
    files={f"Map{ids[key]:03d}.rxdata":serialize(native,EVENT_CLASSES) for key,native in maps.items()}
    private={"names":ids,"start":start,"counts":counts,"sequence":sequence}
    return files,itinerary_file.getvalue().encode("ascii"), private


def stage(base,output):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Hosted disposable Windows only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    output=output.absolute()
    need(base==runner/"BlueFontes" and output==runner/"kalos-full-opening-overlay"
         and not output.exists() and not output.is_symlink(),"Unexpected isolated opening scope")
    original=read(base,"Data/MapInfos.rxdata")
    need(digest(original)==BASE_INDEX,"Published map index changed")
    info=loads(original)
    ids=aliases(info.keys(),[p.name for p in (base/"Data").iterdir()])
    roles=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]
    native=loads(read(base,"Data/Tilesets.rxdata"))
    need(all(type(roles[r]) is int and roles[r] in info for r in ("5","7")),"Donor receipt not in base")
    sheets={r:native_role(base,r,roles[r],native)[0] for r in ("5","7")}
    # Same installed marker allowlist used by the prior green starter QA.
    markers=[]
    for name in (*MARKERS,"Object ball"):
        relative=f"Graphics/Characters/{name}.png"
        if (base/relative).exists() and read(base,relative).startswith(bytes.fromhex("89504e470d0a1a0a")):
            markers.append(name)
    need(bool(markers),"No previously allowed installed QA event marker")
    files,itinerary,private=payload(opening_layouts(),sheets,ids,markers[0])
    output_info=info.copy()
    order=max(row.attrs["@order"] for row in info.values())
    for n,key in enumerate(sorted(ids),1):
        output_info[ids[key]]=ruby("RPG::MapInfo",name=("Kalos QA - "+LABELS[key]).encode("ascii"),
                                   parent_id=0,order=order+n,expanded=False,scroll_x=0,scroll_y=0)
    final=serialize(output_info)
    roundtrip=loads(final)
    need(set(roundtrip)-set(info)==set(ids.values()) and all(roundtrip[k]==v for k,v in info.items()),
         "Original native index was altered")
    story=Path(__file__).resolve().parents[2]/"scripts/regions/KalosOpeningStory.rb"
    output.mkdir()
    for name,raw in {
        **files,"MapInfos.rxdata":final,"itinerary.csv":itinerary,
        "manifest.qa.json":json.dumps(private,sort_keys=True).encode("ascii"),
        "KalosOpeningStory.rb":story.read_bytes(),
    }.items():
        with (output/name).open("xb") as result:
            result.write(raw)
    print("KALOS_11_MAPS_SINGLE_PROFILE_QA_STAGED: "+json.dumps(private["counts"],sort_keys=True),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
