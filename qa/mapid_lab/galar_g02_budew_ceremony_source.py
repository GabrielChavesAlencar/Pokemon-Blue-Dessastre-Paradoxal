"""Review sealed first Hotel/ceremony source IDs and diagram contacts."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import galar_budew_native_blueprint as hotel

ROOT=Path(__file__).resolve().parents[2]
def require(x,msg):
    if not x:raise ValueError(msg)
def main(art,out):
    blob=art.read_bytes()
    # Exact earlier approved sheet that the source graphical role check used.
    want="d0ed269b38a028c0b956f801baf401cbe9e4184d"
    from hashlib import sha1
    require(sha1(b"blob "+str(len(blob)).encode()+b"\x00"+blob).hexdigest()==want,
            "wrong approved Hotel plan")
    m=json.loads(blob)
    require(m["slug"]=="budew-drop" and m["grid"]==[27,21] and m["visual_only"] is True,
            "wrong approved room identity")
    floor={(i,y) for a,y,b in m["walkable_row_spans"] for i in range(a,b+1)}
    require(len(floor)==320 and list(m["portals"].values())==[list(hotel.HOTEL_DOOR_CAP)],
            "wrong approved dry floor or threshold")
    ids=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    slots={v["id"] for v in ids.values()}
    require(not (slots&{hotel.HOTEL_SLOT,hotel.ARENA_SLOT}),
            "numberless staging roles cannot consume a committed MapID")
    doors={hotel.HOTEL_DOOR_CAP,hotel.HOTEL_DOOR_APPROACH}
    occupied={}
    # No battles yet, draw same gear but independently label points as
    # north-only local Actions; no geometric bypass of the hotel exit.
    for k,(i,cap,stand,face,graphic) in hotel.HOTEL.items():
        require(face==8 and cap==(stand[0],stand[1]-1) and {cap,stand}<=floor and
                not (set(occupied.values())&{cap,stand}) and not (doors&{cap,stand}) and graphic,
                "actor would overlap a door, another actor or nonwalkable tile: "+k)
        occupied[i]=cap
    require(len(occupied)==6,"wrong night actor cohort")
    verify=(ROOT/"scripts/regions/GalarBudewFirstNight.rb",ROOT/"scripts/regions/GalarMotostokeCeremony.rb")
    receipt=dict(board_sha256=sha256(blob).hexdigest(),actor_count=6,qa_ids=[hotel.HOTEL_SLOT,hotel.ARENA_SLOT],
                 native=False,hotel_opened=False,ceremony_active=False,installer=False,
                 scripts={p.name:sha256(p.read_bytes()).hexdigest() for p in verify})
    out.write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_BUDEW_CEREMONY_DORMANT_SOURCE_OK actors=6 game=false no_native_fights=true installer=false")

if __name__=="__main__":main(*map(Path,sys.argv[1:]))
