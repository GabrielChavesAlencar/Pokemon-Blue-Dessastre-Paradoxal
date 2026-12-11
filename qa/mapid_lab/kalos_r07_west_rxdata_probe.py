"""Detached R07 West RGSS witness: no bridge opening or installed map edits."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from PIL import Image
import kalos_windows_r06_cross_approval as src
from kalos_windows_r06_rxdata_probe import file, vector
from kalos_r07_bridge_packet_contract import build, E, W, SEALED, WALK

def main(quilt, out):
    src.require(quilt.is_dir() and out.is_dir() and not list(out.iterdir()), "fresh QA paths required")
    root=Path.cwd(); pinned=root/"kalos-provenance"; src.pin(pinned,src.PIN)
    sys.path[:0]=[str(pinned/"qa/kalos_fossil_windows"),str(pinned/"scripts/regions"),str(pinned)]
    import kalos_opening_bundle as b
    import kalos_camphrier as cam
    import kalos_route_seven as seven
    src.require(all(Path(m.__file__).resolve().is_relative_to(pinned) for m in (b,cam,seven)),
                "unexpected source of route serializer")
    data=src.read_json(root)
    events=build(b,cam,seven,data)
    sha=sha256(b.serialize(events,b.EVENT_CLASSES)).hexdigest()
    src.require(sha=="fbc4fefa5893198255d1d50620d41108b82ed6a5db7a3aeb666dca564befd435",
                "R07 approved event proof drift")
    grid=json.loads((quilt/f"{W}-grid.json").read_text(encoding="utf-8"))
    roles,rows=grid["roles"],grid["rows"]
    dry=src.dry_rows(data[E][str(W)]["roles"], WALK)
    src.require(grid["map_id"]==W and len(rows)==52 and all(len(row)==111 for row in rows) and
                len(roles)==115 and set(roles)=={"known_dry","not_attested_dry"}, "West grid differs")
    for y,row in enumerate(rows):
        for x,idx in enumerate(row):
            src.require(type(idx) is int and 0<=idx<len(roles) and
                        (roles[idx]=="known_dry")==((x,y) in dry),"West passage mismatch")
    raw=(quilt/f"{W}-0.png").read_bytes()
    with Image.open(quilt/f"{W}-0.png") as atlas:
        src.require(atlas.size==(256,480),"wrong approved atlas size")
        rgba=sha256(atlas.convert("RGBA").tobytes()).hexdigest()
    crossings=[15]*384+[0 if r=="known_dry" else 15 for r in roles]
    name=b"QA_Kalos_R07_West"
    palette=b.ruby("RPG::Tileset",id=1,name=name,tileset_name=name,autotile_names=[b""]*7,
        panorama_name=b"",panorama_hue=0,fog_name=b"",fog_hue=0,fog_opacity=64,
        fog_blend_type=0,fog_zoom=200,fog_sx=0,fog_sy=0,battleback_name=b"",
        passages=vector(crossings,b.RubyData),
        priorities=vector([5]+[0]*(len(crossings)-1),b.RubyData),
        terrain_tags=vector([0]*len(crossings),b.RubyData))
    obj,walk=b.native_map({"local_tile_slots":[[384+i for i in row] for row in rows]},
        (1,palette.attrs["@passages"].data,len(crossings),set(range(384,len(crossings))),rgba,palette.attrs["@terrain_tags"]))
    src.require(walk==dry and len(walk)==1729 and not walk&SEALED[W],"West reopens later blocked position")
    obj.attrs["@events"]=events[W]
    src.require(set(obj.attrs["@events"])=={1,501},"only return and sign are staged on West")
    mapsha=file(out,"QA_Map5113.rxdata",b.serialize(obj,b.EVENT_CLASSES),b.loads,obj)
    palsha=file(out,"QA_Tilesets.rxdata",b.serialize([None,palette]),b.loads,[None,palette])
    file(out,"QA_Kalos_R07_West.png",raw)
    print("MAPID_KALOS_R07_WEST_RXDATA_OK "+json.dumps({
        "map_id":W,"dry":len(walk),"map_sha256":mapsha,"palette_sha256":palsha,"rgba_sha256":rgba,
        "east_change":False,"late_exits_added":0,"native":False,"mounted":False,"installer":False,
    },sort_keys=True))

if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
