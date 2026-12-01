"""Stage Sycamore in the genuine authored South Lumiose laboratory, hosted QA only."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
library=importlib.util.spec_from_file_location("r04_overlay",ROOT/"qa/kalos_r04_native/overlay.py")
r04=importlib.util.module_from_spec(library)
library.loader.exec_module(r04)
need=r04.need
ORIGIN=(10,15)
PROFESSOR=(10,3)
NPC=302
ROSTER=(("BULBASAUR",10),("CHARMANDER",10),("SQUIRTLE",10))


def native_desk(sheets,ids,sprite):
    # Reuse the exact previous 14-map structure, including the real lab,
    # its doorway, blocked future geography and bound author callbacks.
    files,_,_=r04.make(sheets,ids,sprite)
    lab=r04.opening_layouts(post_viola=True)["LAB_SYCAMORE"]
    role=lab["kanto_map_role"]
    _,dry=r04.native_map(lab,sheets[role])
    mid=ids["LAB_SYCAMORE"]
    parsed=r04.loads(files[f"Map{mid:03d}.rxdata"]).attrs
    documented=r04.post.NPCS["LAB_SYCAMORE"]
    npcs={tuple(x[1]) for x in documented}
    predecessor=r04.ports_for("LAB_SYCAMORE",r04.opening_layouts(post_viola=True),dry)
    need(len(predecessor)==1 and tuple(predecessor[0]["standing"])==ORIGIN,"Lab entry changed")
    compiled=parsed["@events"][NPC]
    need((compiled.attrs["@x"],compiled.attrs["@y"])==PROFESSOR and
         compiled.attrs["@name"]==b"KALOS_PROF_SYCAMORE","Authoritative scientist event missing")
    page,=compiled.attrs["@pages"]
    payload=page.attrs["@list"][0].attrs
    need(page.attrs["@trigger"]==0 and payload["@code"]==355 and
         payload["@parameters"]==[b"BlueKalosPostViola.sycamore"],"Not the native lab script")
    endpoint=(PROFESSOR[0],PROFESSOR[1]+1)
    path=r04.path(ORIGIN,endpoint,dry-npcs-{tuple(predecessor[0]["trigger"])})
    need(len(path)==11,"Canonical doorway-to-desk corridor changed")
    return files,{"map":mid,"private_ids":list(ids.values()),"start":ORIGIN,"desk":endpoint,
                  "event":NPC,"steps":[(*point,d) for point,d in path]}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Detached GitHub Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-sycamore-overlay" and
         not out.exists() and not out.is_symlink(),"Wrong fresh fixture namespace")
    original=r04.read(base,"Data/MapInfos.rxdata")
    need(sha256(original).hexdigest()==r04.BASE_INDEX,"Product base map index changed")
    index=r04.loads(original)
    ids=r04.temporary_ids(index,[p.name for p in (base/"Data").iterdir()])
    receipt=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    native=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(receipt[r]) is int and receipt[r] in index for r in ("5","7")),
         "Native donor receipt not in installed map index")
    sheets={r:r04.native_role(base,r,receipt[r],native)[0] for r in ("5","7")}
    sprites=[m for m in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{m}.png").is_file()
             and r04.read(base,f"Graphics/Characters/{m}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(sprites,"No approved avatar marker")
    files,private=native_desk(sheets,ids,sprites[0])
    replacement=index.copy()
    order=max(row.attrs["@order"] for row in index.values())
    for n,key in enumerate(sorted(ids),1):
        replacement[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+r04.LABELS[key]).encode(),
            parent_id=0,order=order+n,expanded=False,scroll_x=0,scroll_y=0)
    table=r04.serialize(replacement)
    parsed=r04.loads(table)
    need(set(parsed)-set(index)==set(ids.values()) and all(parsed[k]==v for k,v in index.items()),
         "Existing MapInfos rows changed")
    pbs=r04.post.draft_pbs(base,ids)
    # Only the exact two authored Professor battle fragments, not new
    # encounters, global items, graphics, or a gameplay readiness file.
    for path in ("PBS/trainers_kalos_post_viola.txt","PBS/trainer_types_kalos_post_viola.txt",r04.post.RUNTIME):
        files[path]=pbs[path]
    files["MapInfos.rxdata"]=table
    files["manifest.qa.json"]=json.dumps(private,sort_keys=True).encode("ascii")
    for script in ("KalosOpeningStory.rb","KalosCamphrier.rb"):
        files[script]=(ROOT/"scripts/regions"/script).read_bytes()
    out.mkdir()
    (out/"PBS").mkdir()
    for name,raw in files.items():
        with (out/name).open("xb") as f:
            f.write(raw)
    print("KALOS_SYCAMORE_AUTHOR_DESK_STAGED:11 footsteps, event 302, native trainer fragments",flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
