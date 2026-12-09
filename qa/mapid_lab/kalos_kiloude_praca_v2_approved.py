"""Pure QA for approved Kiloude stair revision; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "f759a198aa01d29c6d37aac83a3fe4dd537572da9cf69a48a624640061a21d2a"
FIX = "2deddb1e84276e8780db88b4bee3bd851d61d013d8b32d3200a558fff296a36c"

def need(test, message):
    if not test:
        raise ValueError(message)

def dist(points, start):
    need(start in points, "Blocked dry approach")
    found, q = {start: 0}, deque([start])
    while q:
        x,y = q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y-1),(x,y+1)):
            if p in points and p not in found:
                found[p] = found[x,y]+1
                q.append(p)
    return found

def geometry():
    raw = Path(__file__).with_name("kiloude-praca-v2-geometry.json").read_bytes()
    need(sha256(raw).hexdigest() == FIX, "Unapproved stair fixture")
    g = json.loads(raw)
    need(g["map"] == 5067 and g["comparison_sha256"] == SHOW and
         g["dims"] == [58,37] and g["source_dims"] == [33,24] and
         g["art_change"] == [43273,0] and g["trees"] == 50, "Changed review identity")
    need(g["widths"] == [22,22,21,21,22,23,12,13] and
         g["heights"] == [25,19,26,25,19,28,26,24] and len(g["stairs"]) == 8,
         "Changed stair proportions")
    targets = {"TMV":[0,0],"MAISON":[21,39],"LAGO":[24,59],"SAFARI":[21,68]}
    for i, prefix in enumerate(("source_","")):
        floor = {(x,y) for y,row in g[prefix+"dry"] for x in row}
        dim = g["source_dims" if i == 0 else "dims"]
        need(all(0 <= x < dim[0] and 0 <= y < dim[1] for x,y in floor), "Floor out of extent")
        floor -= {tuple(k) for k in g[prefix+"actors"]}
        points = {k:tuple(v) for k,v in g["source_points" if i == 0 else "view_points"].items()}
        c = dist(floor,points["TMV"])
        need(len(c) == g["pedestrian_cells"][i], "Changed connected area")
        for name,v in points.items():
            need(c.get(v) == dist(floor,v).get(points["TMV"]) == targets[name][i],
                 "Changed roundtrip to "+name)
    return g

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0] = [str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_kiloude_train as t
    import kalos_maison_singles as m
    import kalos_kiloude_rival as r
    import kalos_friend_safari as f
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (bundle,t,m,r,f)), "Wrong source module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    names = {x["id"]:x["symbol"] for x in catalog["maps"]}
    need(catalog["source"]==PIN and [names[i] for i in (5067,5047,5065,5064,5069,5068)]==
         [t.CITY,t.TERMINUS,m.FOYER,r.POND,f.FRONT,f.YARD], "Changed MapID owner")
    modes = {"kiloude_train_mode":[t.TERMINUS], "maison_mode":[t.TERMINUS,m.FOYER],
             "kiloude_rival_mode":[t.TERMINUS,m.FOYER,r.POND],
             "friend_safari_mode":[t.TERMINUS,m.FOYER,f.FRONT]}
    expected={t.TERMINUS:(1,[17,23],[17,22],2,[19,16],[19,15]),
              m.FOYER:(2,[13,4],[13,5],1,[11,15],[11,14]),
              r.POND:(3,[27,7],[27,8],1,[14,17],[14,16]),
              f.FRONT:(4,[28,11],[27,11],1,[9,12],[9,11])}
    for mode,present in modes.items():
        view=bundle.opening_layouts(**{mode:True})
        town=view[t.CITY]
        need(set(town["links"]) == set(present) and len(town["local_tile_slots"])==24 and
             all(len(row)==33 for row in town["local_tile_slots"]), "Wrong plaza scope or extent")
        for key in present:
            p=town["links"][key]
            back=view[key]["links"][t.CITY]
            fallback=sorted(view[key]["links"]).index(t.CITY)+1
            need((p["event"],p["trigger"],p["standing"],back.get("event",fallback),back["trigger"],back["standing"])
                 == expected[key], "Changed return contact "+key)
    need((t.CITY,m.FOYER) in m.GATES and r.EDGE==(t.CITY,r.POND) and
         f.GATE==(f.FRONT,f.YARD), "Changed source gates")
    for mod, gate in ((m,b"BlueKalosMaisonSingles.admitted?"),(r,b"BlueKalosKiloudeRival.eligible?"),
                      (f,b"BlueKalosFriendSafari.visit_allowed?")):
        need(repr(gate).strip("b'") in Path(mod.__file__).read_text(), "Guard expression absent")
    need("native_participation_proof(progress)" in (root/"scripts/regions/KalosKiloudeRival.rb").read_text(),
         "Pond participation check absent")

if __name__ == "__main__":
    g=geometry()
    if sys.argv[1:] != ["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_KILOUDE_PRACA_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5067,sha256=SHOW,stairs=8,art_pixels_outside=0,paths=[39,59,68],dry=393,
            original_peers=[5047,5065,5064,5069],direct_safari_yard=False,events_changed=0,native=False)))
