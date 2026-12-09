"""Detached visual/geometry regression for Map5057; no raster or game writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "4962f1866ab083b2c6ad9f863b3c38f56f5df0d930e8649f00cca0926ac062e1"
FIX = "8f4fecdab3060c89c18072d1c83404578b201a7e3768e57fafd55e78cf8ad1f3"
ACTORS = {"901": ([6,16], [6,17], 10), "902": ([18,16], [17,16], 10),
          "903": ([7,9], [7,10], 16), "904": ([17,9], [16,9], 16),
          "905": ([12,3], [11,3], 25)}
PATCHES = {(6,14,7,15), (17,14,18,15), (8,10,9,11), (15,10,16,11)}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def walk(cells, start):
    need(start in cells, "Blocked approach")
    seen, queue = {start: 0}, deque([start])
    while queue:
        x, y = queue.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in cells and p not in seen:
                seen[p] = seen[x,y]+1
                queue.append(p)
    return seen

def geometry():
    raw = Path(__file__).with_name("cyllage-gym-v2-geometry.json").read_bytes()
    need(sha256(raw).hexdigest() == FIX, "Wrong approved fixture")
    g = json.loads(raw)
    p = g["proof"]
    need((p["map"],p["revision"],p["native_dimensions"]) == (5057,"V2",[25,23]), "Wrong preview")
    floor = set(map(tuple,g["walk"]))
    need(len(g["walk"]) == len(floor) == 195 and all(0<=x<25 and 0<=y<23 for x,y in floor),"Wrong floor")
    need(set(p["actors"]) == set(ACTORS), "Wrong roster")
    dry = floor - {(12,22), *(tuple(v[0]) for v in ACTORS.values())}
    d = walk(dry,(12,21))
    need(len(d) == len(dry) == 189 and (12,12) not in floor, "New center crossing or isolated floor")
    for k,(xy, stand, count) in ACTORS.items():
        a = p["actors"][k]
        need((a["xy"],a["stand"],a["dry_steps_both_ways"]) == (xy,stand,count)
             and sum(abs(x-y) for x,y in zip(xy,stand)) == 1
             and d[tuple(stand)] == walk(dry,tuple(stand))[(12,21)] == count,"Wrong trainer approach")
    patches = p["patches"]
    need(len(patches)==4 and {tuple(a["bounds"]) for a in patches} == PATCHES
         and all(a["footholds"] == 20 and a["native_floor_kept"] for a in patches)
         and sum(a["pixels_changed"] for a in patches)==p["changed_pixels"]==16384
         and p["changed_cells"]==16 and p["pixel_changes_outside_these_four_2x2_patches"]==0
         and p["no_native_geometry_changed"] and p["no_escalada_runtime"],"Unapproved revision scope")
    need(all((x,y) in dry for l,t,r,b in PATCHES for x in range(l,r+1) for y in range(t,b+1)),
         "Wall visual patch intrudes into an anchor or changes the floor mask")
    return floor, p

def source(root,floor,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_cyllage as c
    import kalos_opening_terrain as t
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,c,t)),"Wrong source modules")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in cat["maps"]}
    gym, city = "GINASIO_CYLLAGE","CYLLAGE"
    need(cat["source"]==PIN and rows[5057]["symbol"]==gym and rows[5045]["symbol"]==city and
         rows[5057]["geometry_sha256"]==p["registry_geometry"],"Catalog drift")
    main=b.opening_layouts(cyllage_mode=True)
    m=main[gym]; tab=m["local_tile_slots"]
    need(len(tab)==23 and all(len(row)==25 for row in tab) and
         {(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==floor and
         m["kanto_map_role"]=="36","Pinned floor drift")
    need(set(m["links"])=={city} and m["links"][city]["trigger"]==[12,22] and
         m["links"][city]["standing"]==[12,21] and main[city]["links"][gym]["trigger"]==[24,6] and
         main[city]["links"][gym]["standing"]==[24,7],"Peer transfer drift")
    need({str(e):list(xy) for e,xy,_,_ in c.NPCS[gym]}=={k:v[0] for k,v in ACTORS.items()} and
         c.GATE==("R08_BAIXA","CYLLAGE"),"Trainer or gate drift")
    r=(Path(c.__file__).parent/c.RUNTIME).read_text(encoding="utf-8")
    need(all(x in r for x in ("%w[JAWFOSSIL SAILFOSSIL]", "glittering_flare_entrance glittering_flare_lower glittering_flare_pair",
         "BlueRegions.award(state, REGION, BADGE)", "tm.move == :ROCKTOMB", "pbReceiveItem(:TM39)")),"Rules drift")

if __name__=="__main__":
    floor,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),floor,p)
        print("KALOS_CYLLAGE_GYM_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5057, preview_sha256=SHOW, dims=[25,23], walk=[195,189],
            actor_steps=[10,10,16,16,25], peer=5045, wall_patches=4, changed_tiles=16,
            map_writes=0, events_changed=0, native=False, published=False)))
