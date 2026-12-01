"""Derive checkpoint pixels from original Map032 and its exact donor tileset."""
from collections import Counter
import struct

from crash_recovery import file_bytes
from native_modular_title import blob_sha,rgba_rows
from windows_boot import need
from server.ruby_marshal import loads,text
from windows_continue_state import MAP,MAP_SHA,sha


CAMERA = (144,336)
TILESET = "Graphics/Tilesets/Inside.png"
TILESET_BLOB = "a100dfb30a821539cb4d9b7c78aa7ff96044c327"
TILESET_SIZE = (256,19776)


def table(value,dims):
    count=dims[0]*dims[1]*dims[2]
    need(struct.unpack_from("<5I",value.data)==(3,*dims,count) and
         len(value.data)==20+2*count,"not native 3D original tile table")
    return struct.unpack_from(f"<{count}H",value.data,20)


class AirportOracle:
    def __init__(self, raw_map, art):
        need(sha(raw_map)==MAP_SHA and blob_sha(art)==TILESET_BLOB,"checkpoint map or tiles changed")
        m=loads(raw_map).attrs
        w,h=m["@width"],m["@height"]
        need((w,h,m["@tileset_id"])==(24,26,26),"unexpected native checkpoint geometry")
        layer=w*h
        tile=table(m["@data"],(w,h,3))
        png=rgba_rows(art,TILESET_SIZE)
        groups={}
        for label,x0,x1,y0,y1 in (("left_room",24,204,62,170),("right_room",308,484,62,170),
                                  ("left_floor",22,203,175,285),("right_floor",308,483,175,285)):
            anchors=[]
            hist=Counter()
            spatial=Counter()
            for y in range(y0,y1,7):
                for x in range(x0,x1,7):
                    xx,yy=CAMERA[0]+x,CAMERA[1]+y
                    column,row=xx//32,yy//32
                    i=row*w+column
                    rgb=None
                    for n in (tile[i+2*layer],tile[i+layer],tile[i]):
                        if n==0:
                            continue
                        if n<384:
                            break  # no autotiles in the sampled reference
                        n-=384
                        u,v=n%8*32+xx%32,n//8*32+yy%32
                        r,g,b,a=png[v][4*u:4*u+4]
                        if a==0:
                            continue
                        if a==255:
                            rgb=(r,g,b)
                        break  # refuse semitransparent compositions
                    if rgb is None:
                        continue
                    palette=tuple(c//12 for c in rgb)
                    if hist[palette]>=7 or spatial[(column,row)]>=9:
                        continue
                    hist[palette]+=1
                    spatial[(column,row)]+=1
                    anchors.append(((x,y),rgb))
            need(len(anchors)>=30 and len(hist)>=7 and len(spatial)>=9,
                 f"too little original checkpoint detail in {label}")
            groups[label]=anchors
        self.groups=groups
        self.points=tuple(xy for refs in groups.values() for xy,_ in refs)

    @classmethod
    def from_runtime(cls,runtime):
        ts=loads(file_bytes(runtime/"Data/Tilesets.rxdata"))[26].attrs
        need(text(ts["@tileset_name"])=="Inside" and not ts["@fog_name"] and not ts["@panorama_name"],
             "original tileset mapping or lighting layers changed")
        return cls(file_bytes(runtime/MAP),file_bytes(runtime/TILESET))

    def score(self,frame):
        gs={}
        for label,entries in self.groups.items():
            good=[(xy,rgb) for xy,rgb in entries if frame.get(xy) is not None and
                  max(abs(a-b) for a,b in zip(rgb,frame[xy]))<=8]
            colors=len({tuple(c//12 for c in rgb) for _,rgb in good})
            gs[label]={"match":len(good)>=len(entries)*.92 and colors>=7,
                       "anchors":len(entries),"matched":len(good),"colors":colors}
        return {"groups":gs,"match":all(g["match"] for g in gs.values())}
