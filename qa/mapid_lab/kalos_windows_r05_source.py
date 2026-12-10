"""Prepare the next isolated Windows Kalos overlay above proven R04.

No files in the composed game are changed: this phase creates only a manifest
and exact source candidate inside the verifier's disposable scratch. No actors
are executable and no readiness file or save is written here.
"""
from collections import deque
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess

from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import (
    APPROVED, ATLAS_VERIFY, INDEX, RAW, map_path, passable, portal,
)
from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

REF = "refs/heads/qa/mapid-windows-kalos-r05-source"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ANCHOR = "571c68ae5cb4aead6a622c17e813e72c532506ea"
PROVEN_R04_PALETTE = "add6387e4ff8284f66bf8a09633bb4f31d3b67dd91a55588efab003c0583a14c"
PROVEN_R04_TRAINERS = "b53fe7bcef24e119336ded3afa8770395a39b90746ce45df16a91d29a7768c02"
PROVEN_R04_TRAINER_TYPES = "05c5339e1fe456396a470d1209727a2f028c9318e28ff1cdd7bee5d8b32d56dc"
LAB_GEOMETRY = "4d886787a7ef18a5ab10561a2ad86ecb45e8a5a13f1791de40ce55734f7a0f00"
LAB_APPROVAL = "7dec38072e3280587c0b9e76f6885c4cb027df909d408c12240bec4652edd081"
ATLAS = "Graphics/Tilesets/QA_Kalos_Win_R05_Approved_V3.png"
ATLAS_RGBA = ([256,16640], "f736d75d466a67be9cf4930de41839ffca49d3f3e24f4af18622e9e9e0710c25")
PINNED = {
    "KalosPostViola.rb":"fe7eb9c263ed0870ee0e06e5c4ab940483c1644b",
    "KalosCamphrier.rb":"85f1dedce1adfc6a88ee8a5b76690b84cd0c6907",
    "kalos_post_viola.py":"3358ed59b3b4f3acc905540b22e242b3b123b976",
}
BIND_IDS = (5022,5071,5099,5110)
UNTOUCHED_IDS = (5008,5106,5109,5111,5112,5139)
ROUTES = ((5099,5071),(5099,5110),(5022,5110))
NEIGHBORS = ((0,1),(0,-1),(1,0),(-1,0))
R05_GATE = b"BlueKalosCamphrier.r05_open?"


def sha(raw):
    return sha256(raw).hexdigest()


def blob(raw):
    return sha1(("blob "+str(len(raw))+"\0").encode("ascii")+raw).hexdigest()


def approved_git_blob(checkout,rev,relative,sha_object,sha_bytes):
    working=checkout.resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git","-C",str(working),*args],timeout=20)
    need(git("rev-parse","HEAD").strip().decode("ascii")==rev and
         git("rev-parse","HEAD:"+relative).strip().decode("ascii")==sha_object,
         "Unexpected Git source for "+relative)
    raw=git("cat-file","blob",sha_object)
    need(sha(raw)==sha_bytes and blob(raw)==sha_object,"Changed exact Git bytes for "+relative)
    return raw


def grid(obj,pal):
    return {(x,y) for x in range(obj.attrs["@width"]) for y in range(obj.attrs["@height"])
            if passable(obj,pal,(x,y))}


def moves(floor,start):
    need(start in floor,"Not a dry standing position")
    dist={start:0}
    todo=deque([start])
    while todo:
        x,y=todo.popleft()
        for dx,dy in NEIGHBORS:
            point=(x+dx,y+dy)
            if point in floor and point not in dist:
                dist[point]=dist[(x,y)]+1
                todo.append(point)
    return dist


def inspect_links(maps,pal):
    report=[]
    for a,b in ROUTES:
        ae,avo,ap,aa=portal(maps[a],b)
        be,bvo,bp,ba=portal(maps[b],a)
        expected_gate=R05_GATE if (a,b)==(5099,5110) else None
        aops=ap.attrs["@list"]
        bops=bp.attrs["@list"]
        need([x.attrs["@code"] for x in aops]==
             ([111,201,0,411,355,0,412,0] if expected_gate else [201,0]) and
             [x.attrs["@code"] for x in bops]==[201,0] and
             (not expected_gate or (aops[0].attrs["@parameters"]==[12,expected_gate] and
              aops[4].attrs["@parameters"]==[b"BlueKalosCamphrier.r05_blocked"])),
             "Unexpected R05 or Lab guard/return")
        points=((a, (avo.attrs["@x"],avo.attrs["@y"]),tuple(ba[2:4])),
                (b, (bvo.attrs["@x"],bvo.attrs["@y"]),tuple(aa[2:4])))
        for owner,touch,arrive in points:
            need(sum(abs(e-f) for e,f in zip(touch,arrive))==1 and
                 all(passable(maps[owner],pal,tile) for tile in (touch,arrive)),
                 "Door or arrival is not adjacent/dry")
        report.append({"out":[a,ae,b,aa[2:4]],"back":[b,be,a,ba[2:4]],
                       "guard":expected_gate.decode() if expected_gate else None})
    need(report[0]["out"]==[5099,1,5071,[10,15]] and
         report[0]["back"]==[5071,1,5099,[28,17]] and
         report[1]["out"]==[5099,3,5110,[63,13]],
         "The exact lab or Camphrier event identities/arrivals have changed")
    return report


def preserved(old,new,events):
    duplicate=deepcopy(new)
    for k in events:
        del duplicate.attrs["@events"][k]
    need(duplicate==old,"A receiver map changed outside its new owned events")


def prepare(scratch,game,recipe,head):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_REF")==REF and
         os.getenv("GITHUB_SHA")==head and game.resolve(strict=True).is_relative_to(recipe) and
         scratch==recipe.parent/"scratch","R05 candidate allowed only in its hosted recipe")
    workspace=all_parents(Path(os.environ["GITHUB_WORKSPACE"])).resolve(strict=True)
    ancestry=subprocess.run(["git","-C",str(workspace),"merge-base","--is-ancestor",ANCHOR,head],
                            timeout=10,check=False,capture_output=True)
    need(ancestry.returncode==0,"Candidate not descended from real Windows R04 proof")
    index=plain(game/"Data/MapInfos.rxdata").read_bytes()
    base_pal=plain(game/"Data/Tilesets.rxdata").read_bytes()
    pal=loads(base_pal)
    need(sha(index)==INDEX and len(loads(index))==991 and len(pal)==219 and
         sha(base_pal)==PROVEN_R04_PALETTE and pal[-1].attrs["@id"]==218 and
         sha(plain(game/"Data/trainers.dat").read_bytes())==PROVEN_R04_TRAINERS and
         sha(plain(game/"Data/trainer_types.dat").read_bytes())==PROVEN_R04_TRAINER_TYPES,
         "Prepared Windows R04 is not the already-tested exact compile base")
    mids=sorted(set(BIND_IDS+UNTOUCHED_IDS))
    base={i:plain(game/map_path(i)).read_bytes() for i in mids}
    original={i:loads(v) for i,v in base.items()}
    need(set(original[5008].attrs["@events"])=={1,2,3,4} and
         original[5109].attrs["@tileset_id"]==218 and
         set(original[5099].attrs["@events"])=={2} and
         all(not original[i].attrs["@events"] for i in (5022,5071,5106,5110,5111,5112,5139)),
         "An earlier source does not own its reserved event scope")
    payload=scratch/"windows-kalos-r04-r06-staged"
    verified={}
    for i in (5022,5099,5109,5110):
        name=map_path(i)
        raw=plain(payload/name).read_bytes()
        need(sha(raw)==APPROVED[name],"Detached approval digest changed: "+name)
        verified[i]=loads(raw)
    payload_pal=plain(payload/"Data/Tilesets.rxdata").read_bytes()
    need(sha(payload_pal)==APPROVED["Data/Tilesets.rxdata"] and
         sha(base[5022])==RAW["5022"] and sha(base[5110])==RAW["5110"] and sha(base[5111])==RAW["5111"],"Ownership behind the approved new passage changed")
    need(portal(verified[5099],5109)[1]==portal(original[5099],5109)[1],
         "Earlier reciprocal Santalune route event changed")
    source_r04=deepcopy(verified[5109])
    source_r04.attrs["@tileset_id"]=218
    need(source_r04==original[5109],"R04 no longer equals the proven native route")
    palette_book=loads(payload_pal)
    route=deepcopy(verified[5110])
    shade=deepcopy(palette_book[route.attrs["@tileset_id"]])
    atlas_stem=Path(ATLAS).stem.encode("ascii")
    need([route.attrs["@width"],route.attrs["@height"]]==[65,40] and
         shade.attrs["@tileset_name"]==atlas_stem and
         all(p is None or p.attrs["@tileset_name"]!=atlas_stem for p in pal) and
         not (game/ATLAS).exists(),"Unexpected approved route palette collision")
    shade.attrs["@id"]=219
    route.attrs["@tileset_id"]=219
    complete=pal+[shade]
    raw_atlas=plain(payload/ATLAS).read_bytes()
    tool=plain(Path(os.environ["RUNNER_TEMP"])/"kalos-route-python"/"Scripts"/"python.exe")
    check=subprocess.run([str(tool),"-E","-B","-c",ATLAS_VERIFY,str(payload),json.dumps({ATLAS:ATLAS_RGBA})],
                         check=True,timeout=90,capture_output=True,
                         env={k:v for k,v in os.environ.items() if "TOKEN" not in k.upper()})
    need(json.loads(check.stdout)=={ATLAS:sha(raw_atlas)},"R05 atlas changed since RGBA/negative test")
    old_candidates={}
    for slot in (5,6):
        temp=scratch/f"mapid-kalos-r0{slot}-approved-joint"/"report"
        old_candidates[slot]=(loads(plain(temp/"Map5071.rxdata").read_bytes()),
                              loads(plain(temp/"Tilesets.rxdata").read_bytes()))
    lab=deepcopy(old_candidates[5][0])
    # The predecessor R04 renderer built a different intermediate 5071.
    # The two independently generated later graphs agreed at intake; require
    # the same bytes/geometry plus exact approved Sycamore assets here.
    need(lab==old_candidates[6][0],"Lab differs across exact R05/R06 detached source graphs")
    donor_id=lab.attrs["@tileset_id"]
    donor=old_candidates[5][1][donor_id]
    matches=[]
    for i,entry in enumerate(pal):
        if entry is None:
            continue
        expected=deepcopy(donor)
        expected.attrs["@id"]=i
        if entry==expected:
            matches.append(i)
    # Prefer the same exact owned slot; if renumbered by composition, a
    # unique byte-equivalent stock palette is the only allowed substitute.
    best=donor_id if donor_id in matches and donor_id<218 else (matches[0] if len(matches)==1 else None)
    need(best is not None and best<218,"Lab has no authenticated existing Windows palette")
    lab.attrs["@tileset_id"]=best
    geometry=approved_git_blob(workspace/"approved-5071","58fbcdacdfa0ccadb3275eb6ec3537fe1228c8d5",
                              "qa/mapid_lab/sycamore-lab-v1-geometry.json","f40aaa406800451da9c47d5dc854830c2cb036d5",
                              LAB_GEOMETRY)
    proof=json.loads(geometry)
    need(proof["map"]==5071 and proof["sha"]==LAB_APPROVAL and proof["dims"]==[21,17],
         "Wrong approved Sycamore render identity")
    dims=[lab.attrs["@width"],lab.attrs["@height"]]
    need(dims==proof["dims"],f"Detached Lab dimensions changed: {dims}")
    floor_now=grid(lab,complete)
    floor_pin={tuple(x) for x in proof["walk"]}
    need(floor_now==floor_pin,
         f"Detached Lab floor mismatch: palette={best} actual={len(floor_now)} expected={len(floor_pin)} "
         f"added={sorted(floor_now-floor_pin)[:12]} missing={sorted(floor_pin-floor_now)[:12]}")
    actors=lab.attrs["@events"]
    need(set(actors)=={1,301,302},"Unexpected registered lab events")
    for name,info in proof["actors"].items():
        actor=actors[info["event"]]
        page=actor.attrs["@pages"]
        need(actor.attrs["@id"]==info["event"] and actor.attrs["@name"]==name.encode("ascii") and
             [actor.attrs["@x"],actor.attrs["@y"]]==info["at"] and len(page)==1 and
             page[0].attrs["@trigger"]==0 and
             [cmd.attrs["@code"] for cmd in page[0].attrs["@list"]]==[355,0] and
             page[0].attrs["@list"][0].attrs["@parameters"]==[info["callback"].encode("ascii")],
             "Lab no longer runs its exact original callback")
    walk=grid(lab,complete)-{(10,16),(8,13),(10,3)}
    distances=moves(walk,(10,15))
    need(len(distances)==243 and [distances[tuple(proof["actors"][name]["nearest"])]
                                 for name in ("KALOS_LAB_RECEPTION","KALOS_PROF_SYCAMORE")]==[3,11],
         "Dry laboratory center aisle changed")
    maps={5022:deepcopy(original[5022]),5071:lab,5099:deepcopy(original[5099]),5110:route}
    for mid,dst in ROUTES:
        number,event,_,_=portal(verified[mid],dst)
        need(number not in maps[mid].attrs["@events"] and
             all((e.attrs["@x"],e.attrs["@y"])!=(event.attrs["@x"],event.attrs["@y"])
                 for e in maps[mid].attrs["@events"].values()),"Two owners of a receiver portal")
        maps[mid].attrs["@events"][number]=deepcopy(event)
    for mid,added in ((5022,{portal(maps[5022],5110)[0]}),(5099,{1,3})):
        preserved(original[mid],maps[mid],added)
    need(set(maps[5099].attrs["@events"])=={1,2,3},"Changed R04 or lab event identity in Lumiose")
    links=inspect_links(maps,complete)
    city_floor=grid(maps[5099],complete)
    from_r04=tuple(portal(original[5109],5099)[3][2:4])
    outbound=moves(city_floor,from_r04)
    need(all(t in outbound for t in ((28,16),(28,17),
         (portal(maps[5099],5110)[1].attrs["@x"],portal(maps[5099],5110)[1].attrs["@y"]))),
         "R04 arrival cannot reach the approved lab and R05 gate")
    floor=grid(route,complete)
    from_city=tuple(portal(maps[5099],5110)[3][2:4])
    from_town=tuple(portal(maps[5022],5110)[3][2:4])
    r05_cells=approved_git_blob(workspace/"approved-r05","cd9ff6c85581f98c261b4cab7a61324537145145",
                               "qa/mapid_lab/kalos_r05_v3_cells.json","e98e49b6f67fef0d549cbf3f173b78f7440668a1",
                               "14b2d4759913a866882cf737b263061eea8c9bfb3b94b23fe39f77c65546356e")
    rows=json.loads(r05_cells)["semantic_rows"]
    roles={"sand","paved","steps"}
    dry_roles=roles|{"grass","tall","deep_tall","flower","park"}
    need(floor=={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v in dry_roles},
         "Native R05 passage mask no longer equals approved visual")
    trail={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v in roles}-{(64,13),(0,37)}
    need(moves(trail,from_city).get(from_town)==moves(trail,from_town).get(from_city)==92,
         "Approved R05 dry through-path changed")
    refused=deepcopy(maps)
    portal(refused[5099],5110)[2].attrs["@list"][0].attrs["@parameters"][1]=b"true"
    try:
        inspect_links(refused,complete)
    except ValueError:
        pass
    else:
        raise ValueError("An unconditional R05 early access bypass was admitted")
    source=recipe/"kalos-provenance"/"scripts/regions"
    pins={}
    for label,digest in PINNED.items():
        pins[label]=plain(source/label).read_bytes().replace(b"\r\n",b"\n")
        need(blob(pins[label])==digest,"Changed provider source for "+label)
    import kalos_post_viola as post
    import kalos_opening_bundle as bundle
    need(Path(post.__file__).resolve()==source/"kalos_post_viola.py" and
         Path(bundle.__file__).resolve()==source/"kalos_opening_bundle.py",
         "Pinned recipe source escaped")
    files=post.draft_pbs(game,{"R04":5109})
    need(files["KalosPostViola.rb"].replace(b"\r\n",b"\n")==pins["KalosPostViola.rb"],
         "Detached provider was not recreated from authenticated source")
    trainer=files["PBS/trainers_kalos_post_viola.txt"]
    types=files["PBS/trainer_types_kalos_post_viola.txt"]
    need(trainer.count(b"Pokemon = ")==3 and all(f"Pokemon = {name},10\n".encode() in trainer
         for name in ("BULBASAUR","CHARMANDER","SQUIRTLE")) and
         b"[BLUE_KALOS_SYCAMORE,Sycamore,0]" in trainer and b"[BLUE_KALOS_SYCAMORE]" in types,
         "The exact source Sycamore trainer/type was not built")
    payloads={map_path(mid):serialize(obj,bundle.EVENT_CLASSES) for mid,obj in maps.items()}
    payloads["Data/Tilesets.rxdata"]=serialize(complete)
    need(loads(payloads["Data/Tilesets.rxdata"])[:-1]==pal and all(loads(payloads[map_path(i)])==v
         for i,v in maps.items()),"Prior palettes or map structure don't survive serialization")
    payloads.update({ATLAS:raw_atlas,"Plugins/KalosCamphrier.rb":pins["KalosCamphrier.rb"],
                     "PBS/trainers_kalos_post_viola.txt":trainer,"PBS/trainer_types_kalos_post_viola.txt":types})
    out=all_parents(scratch/"kalos-windows-r05-candidate")
    out.mkdir()
    readback={}
    for name,raw in sorted(payloads.items()):
        f=out/name
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as output:
            output.write(raw)
        need(f.read_bytes()==raw,"Disposable package changed: "+name)
        readback[name]=sha(raw)
    need(all(plain(game/map_path(i)).read_bytes()==raw for i,raw in base.items()) and
         plain(game/"Data/Tilesets.rxdata").read_bytes()==base_pal and
         plain(game/"Data/MapInfos.rxdata").read_bytes()==index and
         not (game/"Data/blue-kalos-post-viola-ready.txt").exists(),
         "R05 preparation touched the proven R04 game")
    summary={"head":head,"tested_r04":ANCHOR,"ids":991,"legacy_doors":20,"new_slot":219,
             "lab_existing_slot":best,"lab_approval":LAB_APPROVAL,"links":links,
             "overlay_preimages":{str(i):sha(raw) for i,raw in base.items()},"staged":readback,
             "sycamore_native_compiled":False,"r05_mounted":False,"r06_mounted":False,
             "early_access_bypass_rejected":True,"candidate_source_only":True,"installed":False,"published":False}
    with (out/"receipt.json").open("x",encoding="utf-8") as output:
        output.write(json.dumps(summary,sort_keys=True)+"\n")
    print("MAPID_WINDOWS_KALOS_R05_SYCAMORE_CANDIDATE_SOURCE_OK "+json.dumps(summary,sort_keys=True),flush=True)
