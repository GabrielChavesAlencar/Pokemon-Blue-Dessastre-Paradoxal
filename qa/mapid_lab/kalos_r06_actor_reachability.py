"""Check R06 authoring hints against the approved dry graph and original actor ownership."""
from collections import Counter
import json
from pathlib import Path
import sys

import kalos_windows_r06_cross_approval as proof

# Map, event, authenticated logical B/W engine coordinates, visual draft hint.
# A hint is not written to the game, and is not proof an actor was played.
ACTORS = {
    5022: ("CAMPHRIER", (76,58), {
        401: ((15,12),(33,54),"KALOS_CASTLE_GUIDE","find_castle"),
    }),
    5106: ("PARFUM_JARDIM", (40,106), {
        401: ((17,26),(44,98),"KALOS_PARFUM_BUTLER","butler"),
        402: ((7,14),(14,65),"KALOS_SHAUNA_WEST","shauna(:west)"),
        403: ((23,14),(66,65),"KALOS_SHAUNA_EAST","shauna(:east)"),
        404: ((10,9),(21,57),"KALOS_TRACKS_WEST","tracks(:west)"),
        405: ((20,9),(59,57),"KALOS_TRACKS_EAST","tracks(:east)"),
    }),
    5139: ("SHABBONEAU", (9,11), {
        401: ((9,4),(9,4),"KALOS_SHABBONEAU_KEEPER","keeper"),
    }),
}

def actors_for(mid, dry, rows, entry, portals):
    w,h=proof.DIMS[mid]
    points=[x[1] for x in rows.values()]
    proof.require(len(points)==len(set(points)) and not (set(points)&portals) and
                  all(0<=x<w and 0<=y<h for x,y in points),
                  "actor conflicts with another actor, portal, or outside map")
    walk=dry-set(points)
    reached=proof.distance(walk,entry)
    results=[]
    for eid, (_,at,name,callback) in rows.items():
        adjacent={p for p in proof.neighbors(*at) if p in reached}
        proof.require(adjacent,"actor has no reachable action tile")
        nearest=min(adjacent,key=lambda v:(reached[v],v))
        reverse=proof.distance(walk,nearest)
        proof.require(reverse.get(entry)==reached[nearest] and
                      sum(abs(a-b) for a,b in zip(nearest,at))==1,"actor approach not reciprocal")
        results.append({"map":mid,"event":eid,"callback":callback,"draft_hint":at,
                        "approach":nearest,"steps":reached[nearest],"source_name":name})
    return results

def main():
    root=Path.cwd(); src=root/"kalos-provenance"
    proof.pin(src,proof.PIN)
    sys.path[:0]=[str(src/"qa/kalos_fossil_windows"),str(src/"scripts/regions"),str(src)]
    import kalos_camphrier as west
    proof.require(Path(west.__file__).resolve().is_relative_to(src),"actor source escaped")
    floors=proof.floors(proof.read_json(root))
    doors={mid:set() for mid in ACTORS}
    for (a,b),(p,q) in proof.PAIRS.items():
        if a in doors:
            doors[a].update(p[1:])
        if b in doors:
            doors[b].update(q[1:])
    results=[]
    for mid,(area,entry,rows) in ACTORS.items():
        proof.require(west.NPCS[area]==tuple((e,v[0],v[2],v[3]) for e,v in rows.items()),
                      "authentic NPC identity mismatch")
        results+=actors_for(mid,floors[mid],rows,entry,doors[mid])
    fake=dict(ACTORS[5106][2])
    m=0
    for invalid in [(40,106),(14,65),(-1,10)]:
        ref=fake[401];fake[401]=(ref[0],invalid,ref[2],ref[3])
        try:
            actors_for(5106,floors[5106],fake,ACTORS[5106][1],doors[5106])
        except ValueError:
            m+=1
    proof.require(m==3 and Counter(r["map"] for r in results)=={5022:1,5106:5,5139:1},
                  "invalid actor accepted or expected actor not accounted for")
    print("MAPID_KALOS_R06_ACTOR_HINTS_OK "+json.dumps({
        "candidate_approaches":results,"negative_cases":m,"event_writes":0,"native":False,
        "open":["R07 bridge sign placement", "authentic sprites", "Furfrou progression", "terrain behavior"],
    },sort_keys=True))

if __name__=="__main__":
    main()
