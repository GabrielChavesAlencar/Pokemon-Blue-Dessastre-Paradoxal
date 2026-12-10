"""Detached approval check of B1 including first-visit and elevator guard."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="b20dddaffc2b21781b905506cd879e41817333470a6a0ab6aef00c37c33452df"
SHOW="5c82ee5991484da610fe11690eef0dee688ad8b0708ec770278187af213367dc"
KEY="LYSANDRE_B1"
PEERS={"R":"LYSANDRE_RECEPCAO","O":"LYSANDRE_ALA_OESTE","L":"LYSANDRE_ALA_LESTE","B":"LYSANDRE_B2"}

def adj(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def walk(f,p):
    assert p in f
    d,q={p:0},deque([p])
    while q:
        a=q.popleft()
        for b in adj(a):
            if b in f and b not in d:
                d[b]=d[a]+1
                q.append(b)
    return d

def number(links,key):
    return {t:p.get("event",i) for i,(t,p) in enumerate(sorted(links.items()),1)}[key]

def geometry():
    raw=Path(__file__).with_name("lysandre-b1-v2-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["portal"];ns=g["actors"]
    assert g["identity"]["id"]==5102 and g["draft_dims"]==[39,39] and g["same_native_gate_source"]
    assert [(o["event"],o["peer"]) for o in p.values()]==[(1,5105),(2,5101),(3,5100),(4,5103)]
    assert [o[0] for o in ns.values()]==[4201,4202] and g["geometry_comparison"]["core_dims"]==[5,4]
    for mode,w,h,idx,count,route,approaches in (
        ("native",27,21,1,190,[19,19,15],[6,14]),("draft",39,39,2,779,[38,38,45],[14,43]),
    ):
        field=mode+"_floor";f=set(map(tuple,g[field]));pairs=[tuple(map(tuple,o[mode])) for o in p.values()]
        actors=[tuple(o[idx]) for o in ns.values()];blocked={*(x for x,y in pairs),*actors}
        assert len(f)==len(g[field])==count+6 and len(blocked)==6 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={pairs[0][0]}
        dry=f-blocked;d={k:walk(dry,a) for k,(t,a) in zip(PEERS,pairs)}
        assert all(a in adj(t) for t,a in pairs) and all(len(x)==count for x in d.values())
        matrix={k:{l:d[k][a] for l,(_,a) in zip(PEERS,pairs)} for k in PEERS}
        assert all(matrix[k][l]==matrix[l][k] for k in PEERS for l in PEERS)
        assert [matrix["R"][k] for k in ("O","L","B")]==route
        assert [min(d["R"][q] for q in adj(o) if q in d["R"]) for o in actors]==approaches
        if mode=="draft":
            assert matrix==g["paths"]["port_steps"] and not f.intersection(map(tuple,g["walls_no_new_mechanics"]))
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_lysandre_wings as wings
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,wings,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5102]==g["identity"]
    first=bundle.opening_layouts(lysandre_entry_mode=True)
    assert KEY not in first and set(first[PEERS["R"]]["links"])=={"CAFE_LYSANDRE"}
    v=bundle.opening_layouts(lysandre_wings_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==21 and all(len(r)==27 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_floor"]))
    for label,sym in PEERS.items():
        p=g["portal"][label];a,b=m["links"][sym],v[sym]["links"][KEY]
        assert rows[p["peer"]]["symbol"]==sym
        assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],sym)==p["event"]
        assert [b["trigger"],b["standing"]]==p["peer_native"]
        if "peer_event" in p:
            assert number(v[sym]["links"],KEY)==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in wings.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    assert wings.GATES[(PEERS["R"],KEY)][0]=="floor" and wings.GATES[(KEY,PEERS["B"])][0]=="elevator"
    assert (PEERS["B"],KEY) not in wings.GATES
    rb=(Path(wings.__file__).parent/wings.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("BlueKalosLysandreEntry.first_fight_won?",
        'wing_keys?(local) && won?(local, :mable) && local[LIFT_KEY] == true',
        "[:celosia, :bryony]", "[:aliana]", "Embarcar para o segundo subsolo",
        "flags.equal?(local) && elevator_open?", "A cabine sul pode subir sem chave"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_B1_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5102,preview_sha256=SHOW,native_dims=[27,21],draft_dims=[39,39],connected=[190,779],
            draft_from_reception=[38,38,45],peers=[5105,5101,5100,5103],first_visit_closed=True,
            elevator_guard_unchanged=True,b2_return_unguarded=True,new_warps=0,native=False,integrated=False)))
