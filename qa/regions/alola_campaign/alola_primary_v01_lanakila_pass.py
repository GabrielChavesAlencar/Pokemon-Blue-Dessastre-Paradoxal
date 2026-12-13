"""Walkable QA bridges for the outdoor sectors omitted from the approved Lanakila montage.

USUM topology redrawn with existing Kanto tiles (not copied source pixels).
Map colors/image are subject to visual review; the route does not require capturing Necrozma.
"""
from alola_primary_v01_lanakila_base import BASE_ART,BASE_OWNER,CAVE_ART,CAVE_OWNER,source as approved
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,connected,dry,layout,masks,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,S,C=6113,6114,6071
OUT=(39,103)
SUMMIT=(26,43)
BLOCK=1207
OWNER={M:"alola:usum:mount_lanakila_middle_and_crater",S:"alola:usum:mount_lanakila_summit"}
MOD="BlueAlolaV01LanakilaPass"
PORTS={
    "first_out":(C,2,(16,1),(16,2),M,(22,29),8,"Caverna inferior para patamar intermediário"),
    "first_back":(M,1,(22,30),(22,29),C,(16,2),2,"Patamar intermediário para caverna inferior"),
    "to_crater":(M,2,(10,2),(10,3),M,(13,67),8,"Patamar intermediário para cratera"),
    "from_crater":(M,3,(13,68),(13,67),M,(10,3),2,"Cratera para patamar intermediário"),
    "to_second":(M,4,(35,53),(34,53),C,(8,58),8,"Cratera para caverna de gelo"),
    "to_crater_from_ice":(C,3,(8,59),(8,58),M,(34,53),4,"Caverna de gelo para cratera"),
    "to_upper":(C,4,(17,32),(17,33),M,(12,98),8,"Caverna de gelo para patamar alto"),
    "to_cave_from_upper":(M,5,(12,99),(12,98),C,(17,33),2,"Patamar alto para caverna de gelo"),
    "to_summit":(M,6,(18,77),(18,78),S,(14,23),8,"Elevador alto para o pico de Lanakila"),
    "to_elevator":(S,1,(14,24),(14,23),M,(18,78),2,"Pico de Lanakila para elevador alto"),
}
def draft(sheet):
    w,h=OUT
    need(masks(sheet,"@passages",BLOCK)&15==15,"Unapproved transfer shortcuts need actual impassable rock")
    z=[[BLOCK]*(w*h),[0]*(w*h),[0]*(w*h)]
    def fill(box,tile):
        x1,y1,x2,y2=box
        need(0<x1<=x2<w-1 and 0<y1<=y2<h-1,"Pass corridor reaches the edge")
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                z[0][y*w+x]=tile
    # Second outdoor landing: southern bend, broad girth, narrow north to the crater.
    for area in [(20,26,24,31),(19,20,25,25),(15,14,24,24),(11,11,20,21),
                 (8,7,17,17),(8,5,13,12),(9,2,11,7)]:
        fill(area,733)
    fill((17,17,21,20),614)
    # Crater: southern walk to circular basin, optional NW item spur above the east exit.
    for y in range(46,63):
        for x in range(4,23):
            if ((x-13)/9)**2+((y-53)/8)**2<=1:
                fill((x,y,x,y),606)
    for area in [(12,58,14,68),(16,52,35,54),(24,41,26,53),(5,40,26,42)]:
        fill(area,606)
    # Third outdoor reach runs from the cave to the upper lift; never touches the crater.
    for area in [(11,94,13,99),(9,92,17,95),(9,87,21,92),(13,84,23,91),
                 (15,80,23,85),(17,77,19,81)]:
        fill(area,733)
    fill((16,86,19,88),614)
    return compile_map({"size":list(OUT),"layers":z},sheet)
def summit(raw,sheet):
    w,h=SUMMIT
    layers=[sum([layer[y*52+26:y*52+52] for y in range(h)],[]) for layer in raw["layers"]]
    return compile_map({"size":[w,h],"layers":layers},sheet)
def mount(raw_out,raw_cave,reg,outer,cave,index,files,old_cave):
    r=reg["maps"]; names={x.casefold() for x in files}
    for mid,owner in OWNER.items():
        need(mid not in index and f"map{mid}.rxdata" not in names and [k for k,v in r.items() if v["id"]==mid]==[owner] and
             r[owner]["state"]=="reserved" and r[owner]["owner"]=="alola","Lanakila extra sector ownership risk")
    official,_=approved(raw_out,raw_cave,reg)
    c=loads(old_cave); cg=layout(c); old=dict(c.attrs["@events"])
    need(cg[:2]==(37,61) and set(old)=={1},"Lanakila pass may only follow the original first entrance")
    maps={C:c,M:draft(outer),S:summit(official,outer)}
    floors={mid:dry(m,cave if mid==C else outer) for mid,m in maps.items()}
    for key,(mid,i,xy,standing,target,landing,face,label) in PORTS.items():
        need({xy,standing}<=floors[mid] and landing in floors[target],"Lanakila sector portal leaves its land")
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,landing,face,f"{MOD}.cross?(:{key})")})
    paths={M:[((22,29),(10,3)),((13,67),(34,53)),((12,98),(18,78))],
           C:[((15,23),(16,2)),((8,58),(17,33))],S:[((14,23),(13,14))]}
    for mid,pairs in paths.items():
        f=floors[mid]-{(e.attrs["@x"],e.attrs["@y"]) for e in maps[mid].attrs["@events"].values()}
        groups=[]
        for a,b in pairs:
            path(a,b,f)
            groups.append(connected(a,f))
        need(all(not s.intersection(t) for n,s in enumerate(groups) for t in groups[n+1:]),
             "Lanakila inter-sector walk bypasses the elevators")
    out={mid:serialize(m,extra_classes=CLASSES) for mid,m in maps.items()}
    need(all(loads(out[mid])==m for mid,m in maps.items()) and layout(c)==cg and c.attrs["@events"][1]==old[1],
         "Draft Lanakila sectors replaced the existing cave or mount")
    return out
