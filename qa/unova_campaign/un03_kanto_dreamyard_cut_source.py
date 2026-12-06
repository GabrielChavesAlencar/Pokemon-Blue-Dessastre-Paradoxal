"""Author a two-state Kanto Cut obstacle in Dreamyard; no event or MapID installation."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from source_inventory import loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES
from un03_kanto_corridor_draft import source_cases
from un03_dreamyard_tree_draft import TREE_TILE, geometry


def source(archive, *, detached_output=None):
    detached={}
    report,tile=source_cases(archive,detached_output=detached)
    seed=detached["dreamyard"][0]
    city=loads(detached["striaton"][0])
    closed=loads(seed)
    table=closed.attrs["@data"]
    w,h=closed.attrs["@width"],closed.attrs["@height"]
    require((w,h)==(34,24) and not closed.attrs["@events"],"wrong Dreamyard specimen")
    width=2*w*h
    buf=bytearray(table.data)
    evidence=report["tiles"]
    fence=evidence["fence_barrier"]["tile"]
    tree=evidence["tree_barrier"]["tile"]
    path=evidence["path"]["tile"]
    def put(buf,z,x,y,id):
        struct.pack_into("<H",buf,20+width*z+2*(x+y*w),id)
    for y in range(1,h-1):
        put(buf,1,TREE_TILE[0],y,fence)
    put(buf,1,*TREE_TILE,tree)
    table.data=bytes(buf)
    opened=deepcopy(closed)
    put(buf,0,*TREE_TILE,path)
    put(buf,1,*TREE_TILE,0)
    opened.attrs["@data"].data=bytes(buf)
    delta=[(i//(w*h),i%w,i//w%h) for i,(x,y) in enumerate(zip(
         struct.unpack_from(f"<{3*w*h}H",table.data,20),
         struct.unpack_from(f"<{3*w*h}H",opened.attrs["@data"].data,20))) if x!=y]
    require((1,*TREE_TILE) in delta and set(delta)<={(0,*TREE_TILE),(1,*TREE_TILE)},
            "cut modified a tile other than the obstruction")
    raw={n:serialize(m,EVENT_CLASSES) for n,m in {"closed":closed,"open":opened,"city":city}.items()}
    masks={n:loads(bytes_) for n,bytes_ in raw.items()}
    paths=geometry(masks,[None,tile])
    require(paths==[25,25,31],"Kanto corridors drifted from the approved itinerary")
    if detached_output is not None:
        detached_output.update(raw)
    return {"paths":paths,"cut_tile":TREE_TILE,"closed_bypass":False,"delta":delta,
            "palette_sha256":report["selected_from_outside_sha256"],"map_checksums":
                {k:sha256(bytes_).hexdigest() for k,bytes_ in raw.items()},
            "engine_tested":False,"events":0,"map_ids_added":0,"archives_uploaded":0,"published":False}


if __name__=="__main__":
    print("UNOVA_UN03_KANTO_DREAMYARD_CUT_SOURCE_ONLY",
          json.dumps(source(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
