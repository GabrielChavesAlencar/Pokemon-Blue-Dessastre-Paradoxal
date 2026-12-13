"""Approved Shady House ground floor, clues corridor, and sealed Guzma room."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,masks,need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

P,S=6008,6070
MOD="BlueAlolaV01ShadyClues"
PIN="4d66a6497c8d3c3bb1f50d3e6f8b70ecb589624d8de4631c8c633aed9d7b063a"
ATLAS="a8a6876f9693d174dfd879cdb0d2e04267543538087f8e974ec86cdfddbe6865"
OFFSETS=[(0,0),(0,26),(5,49)]
SHAPE=[34,67]
PORTS={
    "into_house":(P,2,(26,9),(26,10),S,(17,20),8,"Porta de Shady House"),
    "out_house":(S,1,(17,21),(17,20),P,(26,10),2,"Shady House para Po Town"),
    "into_upper":(S,2,(5,6),(5,7),S,(4,42),8,"Escada oeste para o andar superior"),
    "out_upper":(S,3,(4,43),(4,42),S,(5,7),2,"Andar superior para o térreo"),
}
ACTORS={
    "poison_note":(4,(4,5),(4,6),8,"Bilhete Poison Jab",""),
    "cocoa_note":(5,(29,5),(29,6),8,"Bilhete Tapu Cocoa",""),
    "bounsweet_note":(6,(6,33),(6,34),8,"Bilhete Bounsweet",""),
    "guard":(7,(28,42),(28,41),2,"Guarda das três senhas","NPC_USUM_Skull_Grunt_Man"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");rows=reg["maps"];k="alola:usum:shady_house"
    need([a for a,v in rows.items() if v["id"]==S]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Shady House owner or approved matrix changed")
    d=json.loads(b)
    need(d["map_id"]==S and d["number"]==18 and not d["functional_transfers"] and
         [x["size"] for x in d["sectors"]]==[[34,22],[34,19],[23,18]] and
         all(x["atlas_sha256"]==ATLAS for x in d["sectors"]),"Shady House approved floors changed")
    return d["sectors"]

def build(sectors,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"Shady floor separator is not a wall")
    z=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (ox,oy),sector in zip(OFFSETS,sectors):
        sw,sh=sector["size"]
        for dy in range(sh):
            i=(oy+dy)*w+ox
            for layer in range(3):
                z[layer][i:i+sw]=sector["layers"][layer][dy*sw:(dy+1)*sw]
    return compile_map({"size":SHAPE,"layers":z},t)

def mount(raw,city,reg,outside,inside,index,files):
    need(S not in index and "map6070.rxdata" not in {p.casefold() for p in files},"Shady House ID occupied")
    p=loads(city);g=layout(p);old=dict(p.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2} and (old[2].attrs["@x"],old[2].attrs["@y"])==(26,9),
         "Shady House needs the canonical Po Town door")
    del p.attrs["@events"][2]
    s=build(source(raw,reg),inside);maps={P:p,S:s}
    for key,(m,i,xy,_,dst,land,d,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,xy,dst,land,d,f"{MOD}.{key}?")})
    for key,(i,at,_,_,label,sprite) in ACTORS.items():
        add_new(s,{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)})
    f=dry(s,inside)-{v[1] for v in ACTORS.values()}-{xy for m,_,xy,*_ in PORTS.values() if m==S}
    starts=[(17,20),(4,42),(16,65)]
    regions=[connected(p,f) for p in starts]
    need(all(not a.intersection(b) for i,a in enumerate(regions) for b in regions[i+1:]) and
         {(4,6),(29,6),(5,7)}<=regions[0] and {(6,34),(28,41)}<=regions[1] and (26,10) in dry(p,outside),
         "Shady House floors and clues not geometrically isolated/reachable")
    paths={}
    for k,a,b in [
       ("poison",(17,20),(4,6)),("cocoa",(4,6),(29,6)),("stairs",(29,6),(5,7)),
       ("bounsweet",(4,42),(6,34)),("guard",(6,34),(28,41)),
       ("upper-return",(28,41),(4,42)),("floor-return",(5,7),(17,20)),
    ]:
        paths[k]=path(a,b,f)
    out={m:serialize(x,extra_classes=CLASSES) for m,x in maps.items()}
    need(all(loads(x)==maps[i] for i,x in out.items()) and layout(p)==g and old[1]==p.attrs["@events"][1],
         "Shady House altered approved Po Town or the return gate")
    return out,paths
