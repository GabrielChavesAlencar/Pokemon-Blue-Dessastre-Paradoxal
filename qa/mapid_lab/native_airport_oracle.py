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


class HighAirportOracle:
    """Accept only exact disk-B witness; blank low map and serialized A are controls."""
    def __init__(self, raw_map, art, overlay):
        from high_continue_overlay import CELLS
        self.low=AirportOracle(raw_map,art)
        png=rgba_rows(art,TILESET_SIZE)
        all_witness_cells={xy for cells in CELLS.values() for xy in cells}
        self.static={name:[(xy,rgb) for xy,rgb in points
                           if ((xy[0]+CAMERA[0])//32,(xy[1]+CAMERA[1])//32) not in all_witness_cells]
                     for name,points in self.low.groups.items()}
        need(all(len(v)>=25 for v in self.static.values()),"not enough unchanged room geometry")
        self.witness={}
        self.controls={}
        actual={label:table(loads(b).attrs["@data"],(24,26,3))
                for label,b in (("disk-B",overlay.disk),("serialized-A",overlay.serialized),("low-32",raw_map))}

        def tile_rgb(tile,u,v):
            n=tile-384
            xx,yy=n%8*32+u,n//8*32+v
            px=png[yy][4*xx:4*xx+4]
            return tuple(px[:3]) if px[3]==255 else None

        def different(a,b):
            return max(abs(x-y) for x,y in zip(a,b))>=22

        for zone,cells in CELLS.items():
            refs=[]
            rivals={"serialized-A":[],"low-32":[]}
            for (x,y),(a,b) in cells.items():
                ids={label:t[y*24+x] for label,t in actual.items()}
                need(ids=={"disk-B":b,"serialized-A":a,"low-32":472},"wrong saved/disk witness bytes")
                for v in (4,9,14,19,24,29):
                    for u in (5,10,15,20,25):
                        colors={label:tile_rgb(n,u,v) for label,n in ids.items()}
                        want=colors["disk-B"]
                        if not want or not all(colors[label] and different(want,colors[label]) for label in rivals):
                            continue
                        xy=(32*x+u-CAMERA[0],32*y+v-CAMERA[1])
                        if not (0 <= xy[0] < 512 and 0 <= xy[1] < 384):
                            continue
                        refs.append((xy,want))
                        for label in rivals:
                            rivals[label].append((xy,colors[label]))
            need(len(refs)>=30 and len({rgb for _,rgb in refs})>=5,
                 "missing independent disk-only witness colors")
            self.witness[zone]=refs
            self.controls[zone]=rivals
        self.groups={**self.static,**self.witness}
        self.points=tuple(dict.fromkeys(xy for g in self.groups.values() for xy,_ in g))

    @classmethod
    def from_runtime(cls,runtime,overlay):
        overlay.verify(runtime,disk=True)
        ts=loads(file_bytes(runtime/"Data/Tilesets.rxdata"))[26].attrs
        need(text(ts["@tileset_name"])=="Inside" and not ts["@fog_name"] and not ts["@panorama_name"],
             "original tileset mapping or lighting layers changed")
        return cls(file_bytes(runtime/MAP),file_bytes(runtime/TILESET),overlay)

    def score(self,frame):
        def count(refs):
            return sum(frame.get(xy) is not None and max(abs(a-b) for a,b in zip(rgb,frame[xy]))<=8
                       for xy,rgb in refs)
        groups={}
        for label,refs in self.groups.items():
            good=count(refs)
            rivals={name:count(ref) for name,ref in self.controls.get(label,{}).items()}
            passed=good>=len(refs)*(.96 if rivals else .92)
            passed=passed and all(n<=len(refs)*.03 for n in rivals.values())
            groups[label]={"match":passed,"anchors":len(refs),"matched":good,"negative_control_matches":rivals}
        return {"groups":groups,"match":all(x["match"] for x in groups.values())}
