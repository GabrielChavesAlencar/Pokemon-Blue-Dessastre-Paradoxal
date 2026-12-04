"""AP05: preflight and compile-only assembly of the three sealed Alola terrains."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile

import alola_iki_stage as iki
import alola_mahalo_stage as mahalo
import alola_route01_stage as route
from server.ruby_marshal import loads

IDS=(6000,6010,6028)
DELTAS={"N":(0,-1),"S":(0,1),"E":(1,0)}
EXPECTED={
    6000:("alola:usum:iki_town",29,27,{"N":(14,1),"S":(14,25)}),
    6010:("alola:usum:route_01",34,29,{"N":(7,1),"E":(32,24)}),
    6028:("alola:usum:mahalo_trail",26,31,{"S":(18,29),"N":(13,1)}),
}
need=iki.need


def routes():
    i,di=iki.plans()
    r,dr=route.layout()
    m,dm=mahalo.load_plan()
    need({di,dr,dm} == {276},"Kanto Outside owner differed between authors")
    li,bi=iki.cells(i)
    lr,br,pr=route.terrain(r)
    lm,bm,pm=mahalo.draw(m)
    w,h=i["size"]
    iki.verify_walk(i,{(x,y) for x in range(w) for y in range(h)}-bi)
    route.verify(r,lr,br,pr)
    mahalo.verify(m,lm,bm,pm)
    need(i["future_ports"]=={"south":r["key"],"north":m["key"]}
         and m["ports"]["south"]["key"] == i["key"] and r["closed_ports"]["north"] == i["key"],
         "the authored maps do not mutually describe their intents")
    return {6000:(i,li,bi),6010:(r,lr,br),6028:(m,lm,bm)},di


def verify(topology, diagrams):
    need(topology["schema"] == 1 and topology["maps"] == {str(k):EXPECTED[k][0] for k in IDS}
         and tuple(sorted(diagrams)) == IDS and topology["excluded_map_ids"] == [6029]
         and topology["source_state"] == "terrain_only_no_travel_no_story","wrong AP05 identities or scope")
    for mid,doc in diagrams.items():
        need(doc[0]["key"] == EXPECTED[mid][0] and tuple(doc[0]["size"]) == EXPECTED[mid][1:3],
             f"geometry changed outside the isolated AP05 topology: {mid}")
    used=set()
    def edge(e):
        mid,d=e["id"],e["dir"]
        need(mid in EXPECTED and d in DELTAS and (mid,d) not in used,"unknown or duplicated port")
        point=tuple(e["stand"])
        need(point == EXPECTED[mid][3].get(d),"port moved without review")
        dx,dy=DELTAS[d]
        x,y=point
        gate=x+dx,y+dy
        blocked=diagrams[mid][2]
        need(point not in blocked and gate in blocked,"a planned port is open or cannot be approached")
        w,h=EXPECTED[mid][1:3]
        need(gate[0] in (0,w-1) or gate[1] in (0,h-1),"port is not at the outside boundary")
        used.add((mid,d))
        return mid,d
    pairs=set()
    for p in topology["closed_pairs"]:
        need(p["status"] == "sealed" and len(p["edges"]) == 2,"enabled or incomplete planned seam")
        pairs.add(frozenset(edge(g) for g in p["edges"]))
    need(pairs=={frozenset({(6010,"N"),(6000,"S")}),frozenset({(6000,"N"),(6028,"S")})},
         "only Route 1—Iki—Mahalo may be represented")
    more={}
    for e in topology["unresolved"]:
        need(e["status"] == "sealed" and not isinstance(e.get("destination"),int)
             and not ("destination_id" in e),"unresolved destination acquired an ID or opened")
        more[edge(e)] = e["destination"]
    need(more=={(6010,"E"):"hauoli_outskirts_not_linked",(6028,"N"):"pending:alola_plank_bridge"},
         "do not substitute Ruins for Plank Bridge")
    need(len(used)==6,"wrong opening scope")
    return len(used)


def ensure_available(index, filenames):
    used={a.casefold() for a in filenames}
    need(all(mid not in index and f"map{mid}.rxdata" not in used for mid in IDS),
         "a terrain ID is occupied in the original index or on disk")


def merge_record(base, combined, incoming, mid):
    need(mid in IDS and mid not in combined and set(incoming) == set(base)|{mid}
         and all(incoming[k] == v for k,v in base.items()),
         "individual overlay changed the upstream index or included an unauthorized ID")
    row=incoming[mid]
    need(row.name == "RPG::MapInfo" and row.attrs["@parent_id"] == 0,"wrong mounted map class")
    # Builders each see the same source and choose the same next order. Keep
    # the source ordering unchanged and assign unique orders to these 3 rows.
    row=type(row)(row.name,dict(row.attrs))
    row.attrs["@order"]=max(v.attrs["@order"] for v in combined.values())+1
    combined[mid]=row


def verify_rpg_map(blob, mid, palette_slot, expected_layers):
    obj=loads(blob)
    a=obj.attrs
    w,h=EXPECTED[mid][1:3]
    need(obj.name == "RPG::Map" and (a["@width"],a["@height"]) == (w,h)
         and a["@tileset_id"] == palette_slot and a["@events"] == {}
         and a["@encounter_list"] == [] and a["@autoplay_bgm"] is False
         and a["@autoplay_bgs"] is False, "new map is not the sealed terrain with approved palette")
    mat=a["@data"]
    need(mat.name == "Table" and struct.unpack_from("<5I",mat.data) == (3,w,h,3,3*w*h)
         and len(mat.data)==20+6*w*h, "RXDATA Table is not canonical")
    actual=tuple(x for x, in struct.iter_unpack("<H",mat.data[20:]))
    need(actual==tuple(tile for plane in expected_layers for tile in plane),
         "merged terrain differs from the authored tile plan")


def stage(game,out,diagrams,donor):
    from stage import serialize
    need(not out.is_symlink(),"scratch output must not be a symlink")
    out=out.resolve()
    need(not os.path.lexists(out) and not out.is_relative_to(game) and not game.is_relative_to(out),
         "choose a new scratch output outside the input game")
    index_bytes=iki.read(game,"Data/MapInfos.rxdata")
    tiles_bytes=iki.read(game,"Data/Tilesets.rxdata")
    existing=loads(index_bytes)
    ensure_available(existing,(p.name for p in (game/"Data").iterdir()))
    need(donor in existing,"Kanto Pallet owner is missing")
    slot=loads(iki.read(game,f"Data/Map{donor:03}.rxdata")).attrs["@tileset_id"]
    combined=dict(existing)
    with tempfile.TemporaryDirectory(prefix=".alola-ap05-",dir=out.parent) as work:
        tmp=Path(work)
        final=tmp/"compiled-overlay"
        (final/"Data").mkdir(parents=True)
        hashes={}
        for mid in IDS:
            d,layers,blocked=diagrams[mid]
            component=tmp/str(mid)
            if mid==6000:
                receipt=iki.build(game,component,d,donor)
            elif mid==6010:
                receipt=route.assemble(game,component,d,donor,layers,blocked)
            else:
                receipt=mahalo.export_overlay(game,component,d,donor,layers,blocked)
            mapname=f"Map{mid}.rxdata"
            raw=iki.read(component,f"Data/{mapname}")
            rindex=iki.read(component,"Data/MapInfos.rxdata")
            need(hashlib.sha256(raw).hexdigest()==receipt["map_sha256"] and
                 hashlib.sha256(rindex).hexdigest()==receipt["index_sha256"],"bad individual overlay receipt")
            verify_rpg_map(raw,mid,slot,layers)
            merge_record(existing,combined,loads(rindex),mid)
            (final/"Data"/mapname).write_bytes(raw)
            hashes[str(mid)]=receipt["map_sha256"]
        ensure_available(loads(iki.read(game,"Data/MapInfos.rxdata")),(p.name for p in (game/"Data").iterdir()))
        need(iki.read(game,"Data/MapInfos.rxdata")==index_bytes and
             iki.read(game,"Data/Tilesets.rxdata")==tiles_bytes,"source index or palette changed meanwhile")
        expected=set(existing)|set(IDS)
        need(set(combined)==expected and all(combined[k]==v for k,v in existing.items()),
             "combined index lost upstream records")
        raw=serialize(combined)
        (final/"Data/MapInfos.rxdata").write_bytes(raw)
        proof={"marker":"MAPID_ALOLA_AP05_THREE_SEALED_RXDATA_STAGED","maps":hashes,
               "stock_preserved":len(existing),"index_sha256":hashlib.sha256(raw).hexdigest(),
               "links_enabled":0,"events_enabled":0,"native_tested":False}
        (final/"alola-opening-topology-receipt.json").write_text(json.dumps(proof,indent=2)+"\n",encoding="utf8")
        need(not os.path.lexists(out),"destination appeared during stage")
        final.rename(out)
    return proof


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--game",type=Path)
    a.add_argument("--output",type=Path)
    args=a.parse_args()
    if (args.game is None) != (args.output is None):
        a.error("provide both --game and --output or neither")
    topology=json.loads((iki.HERE/"alola_opening_topology.json").read_text(encoding="utf8"))
    diagrams,donor=routes()
    verify(topology,diagrams)
    if args.game:
        print(json.dumps(stage(args.game.resolve(strict=True),args.output,diagrams,donor)))
    else:
        print("MAPID_ALOLA_AP05_THREE_MAP_TOPOLOGY_OK maps=3 sealed_endpoints=6 unresolved_destinations=2 enabled_links=0")


if __name__ == "__main__":
    main()
