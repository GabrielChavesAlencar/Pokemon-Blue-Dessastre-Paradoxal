"""Cross-check the authentic Dark Cave ports without transplanting HGSS tiles.

pret/pokeheartgold fielddata/zone_event is a reconstruction of original map/
warp data, not the edited Aenaon RPG Maker layout. Indexed return ports identify
relationships only, never local runtime coordinates. The author archive's own
map data, tilesets and supplied connections are audited separately.
"""
from collections import deque
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys

from qa.unified_campaign import johto_author_connections as graph
from qa.unified_campaign import johto_author_geometry as room
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads, text

ROOT=Path(__file__).resolve().parents[2]
PINS={
    "MAP_DARK_CAVE_ROUTE_45_SIDE":("120_D42R0101.json","dcd8310120bb59a0db085c8f13f0334d2b8e0cf6",139,1060,"Dark Cave East",22),
    "MAP_DARK_CAVE_ROUTE_31_SIDE":("169_D42R0102.json","b903fc6ae9e3fc8a34cc8a25b25203050152e66b",107,1029,"Dark Cave West",22),
    "MAP_ROUTE_31":("032_R31.json","982c001ac3fa7564ec4d34a21febae15bc8fd09d",106,1028,"Route 31",23),
    "MAP_ROUTE_45":("044_R45.json","b36cb5bc716aa44c648aba420d1251a6b473520a",138,1059,"Route 45",23),
    "MAP_ROUTE_46":("045_R46.json","9e85eda1321e205a4a0fe5b291dcf867e4d8520b",140,1061,"Route 46",23),
}
EAST,WEST,R31,R45,R46=PINS
CAVES={EAST,WEST}
DESIGNATED=(((EAST,0),(WEST,1)),((EAST,1),(R45,0)),((WEST,0),(R31,2)),((WEST,2),(R46,2)))
DIR=((1,0),(-1,0),(0,1),(0,-1))
INF="Data/MapInfos.rxdata"
PAL="Data/Tilesets.rxdata"
CON=graph.MEMBER.removeprefix(room.ROOT+"/")


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_identity(d):
    selected={frozenset((a,b)) for a,b in DESIGNATED}
    observed=set()
    for origin in PINS:
        warps=d[origin]["warps"]
        for i,w in enumerate(warps):
            to=w["header"]
            if to not in PINS or not ({origin,to}&CAVES):
                continue
            j=w["anchor"]
            need(type(j) is int and 0<=j<len(d[to]["warps"]),"unrecognized original entrance index")
            back=d[to]["warps"][j]
            need(back["header"]==origin and back["anchor"]==i,"broken original reciprocal port")
            observed.add(frozenset(((origin,i),(to,j))))
    need(observed==selected,"original relation differs; never reuse its coordinates")
    return selected


def primary(path):
    d={}
    for k,(n,tag,*_) in PINS.items():
        payload=(path/n).read_bytes()
        h=hashlib.sha1(f"blob {len(payload)}\0".encode("ascii")+payload).hexdigest()
        need(h==tag,"wrong pinned HGSS zone-event definition")
        d[k]=json.loads(payload)
    native_identity(d)
    # Wrong return and a false new route cannot count as a source match.
    from copy import deepcopy
    bad=deepcopy(d)
    bad[WEST]["warps"][0]["anchor"]=1
    for corrupt in (bad, {**d,R46:{**d[R46],"warps":d[R46]["warps"][:-1]}}):
        try:
            native_identity(corrupt)
        except ValueError:
            pass
        else:
            raise AssertionError("false original topology accepted")
    return {"marker":"JOHTO_JV21_HGSS_DARK_CAVE_RELATION_OK",
            "native_reciprocal_pair_count":4,"indexed_zone_events":5,
            "uses_hgss_coords_in_blue":False,"negative_inputs_refused":2}


def table(node,dim):
    shape, x,y,z,n=struct.unpack_from("<5I",node.data)
    need(shape==dim and 1<=x<=65536 and 1<=y<=5000 and 1<=z<=3 and (dim!=1 or (y,z)==(1,1)) and
          n==x*y*z and len(node.data)==20+2*n,"invalid exact native Table")
    return (x,y,z),struct.unpack_from(f"<{n}H",node.data,20)


def components(points):
    left=set(points)
    counts=[]
    while left:
        p=left.pop()
        q=deque([p])
        n=1
        while q:
            x,y=q.popleft()
            for dx,dy in DIR:
                v=x+dx,y+dy
                if v in left:
                    left.remove(v)
                    q.append(v)
                    n+=1
        counts.append(n)
    return sorted(counts,reverse=True)


def geometry(parts):
    meta,tiles=(loads(parts[k]) for k in (INF,PAL))
    inventory=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text())["maps"]
    results={}
    for name,(_file,_pin,src,target,title,index) in PINS.items():
        blob=parts[f"Data/Map{src:03d}.rxdata"]
        candidates=[m for m in inventory if m["source_id"]==src]
        need(len(candidates)==1 and
             (candidates[0]["id"],candidates[0]["title"],candidates[0]["tileset"],candidates[0]["sha256"])==
             (target,title,index,sha(blob)) and text(meta[src].attrs["@name"])==title,"author room identity drift")
        native=loads(blob)
        a=native.attrs
        need(native.name=="RPG::Map" and a["@tileset_id"]==index,"wrong reviewed geometry palette")
        p=tiles[index].attrs
        need(p["@id"]==index,"tileset identity drift")
        signatures=tuple(zip(*(table(p[k],1)[1] for k in
                              ("@passages","@priorities","@terrain_tags")),strict=True))
        (w,h,z),values=table(a["@data"],3)
        need((w,h,z)==(a["@width"],a["@height"],3) and max(values)<len(signatures),"layer/tileset mismatch")
        width=w*h
        field={}
        for i in range(width):
            s=[signatures[v] for v in (values[i+width*l] for l in range(3)) if v]
            field[i%w,i//w]=bool(values[i] and s and all(v==(0,0,0) for v in s))
        dry={p for p,v in field.items() if v}
        # Deliberately exclude any priority tile or nonzero tag. Zero here is
        # not an impossibility proof for Surf/ledge or an interior warp.
        dry_rims={"North":[x for x in range(w) if (x,0) in dry and (x,1) in dry],
                   "South":[x for x in range(w) if (x,h-1) in dry and (x,h-2) in dry],
                   "West":[y for y in range(h) if (0,y) in dry and (1,y) in dry],
                   "East":[y for y in range(h) if (w-1,y) in dry and (w-2,y) in dry]}
        text_events=sorted(text(e.attrs["@name"]) for e in a["@events"].values())
        transfer_count=sum(
            c.attrs["@code"]==201 for e in a["@events"].values() for page in e.attrs["@pages"] for c in page.attrs["@list"])
        results[src]={"preview":target,"title":title,"size":[w,h],"events":len(text_events),
                      "native_transfer_event_commands":transfer_count,"rim":dry_rims,
                      "dry_cells":len(dry),"largest_dry_cluster":max(components(dry),default=0)}
    return results


def crosscheck(author,raw):
    a=graph.authored_graph(raw)
    rows=a["connections"]
    output=[]
    for (u,_),(v,_) in DESIGNATED:
        j,k=PINS[u][2],PINS[v][2]
        matching=[r for r in rows if {r["from_id"],r["to_id"]}=={j,k}]
        result={"pair":[author[j]["preview"],author[k]["preview"]],"direct_author_edges":len(matching),
                "plain_dry_border_overlaps":[]}
        for r in matching:
            x,y=r["from_offset"],r["to_offset"]
            aa=author[r["from_id"]]["rim"][r["from_edge"]]
            bb=author[r["to_id"]]["rim"][r["to_edge"]]
            result["plain_dry_border_overlaps"].append(len({i-x for i in aa}&{j-y for j in bb}))
        output.append(result)
    return {"marker":"JOHTO_JV21_DARK_CAVE_AUTHOR_LINK_AUDIT_OK","archive_sha256":source.SHA256,
            "exact_maps":len(author),"primary_relationships":output,
            "author_map_counts":[{**{k:v for k,v in m.items() if k!="rim"},
                                  "plain_dry_rim_counts":{k:len(v) for k,v in m["rim"].items()}}
                                 for m in author.values()],
            "no_hgss_coordinates_imported":True,"darkness_or_flash_edit":False,
            "events_added":0,"new_mapids":0,"tiles_edited":0,"installed":False,"native":False}


def source_port_audit(cache):
    keys=[INF,PAL,*[f"Data/Map{x[2]:03d}.rxdata" for x in PINS.values()],CON]
    reviewed=room.reviewed()
    pinned={k:reviewed[k] if k!=CON else [graph.LENGTH,graph.DIGEST] for k in keys}
    seven=Path(shutil.which("7z")).resolve(strict=True)
    archive=source.acquire(cache)
    raw=room.sevenzip_reader(seven,archive,[room.ROOT+"/"+key for key in keys])
    parts=room.checked_stream(raw,pinned)
    return crosscheck(geometry(parts),parts[CON])


if __name__=="__main__":
    folder=Path(sys.argv[1])
    print(json.dumps(primary(folder),sort_keys=True),flush=True)
    if len(sys.argv)==3:
        print(json.dumps(source_port_audit(Path(sys.argv[2])),sort_keys=True))
