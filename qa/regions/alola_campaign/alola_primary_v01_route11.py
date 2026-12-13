"""Install the approved USUM Route 11 without opening an unmounted Route 12."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R,C,G=6020,6006,6057
MOD="BlueAlolaV01Route11"
PIN="9e3e592793af87352c43fe250989ebe64d6957d2cb38b6bcb0314a528d0b72a2"
PORTS={
    "into_route":(C,7,(19,51),(19,50),R,(6,1),8,"Malie para Rota 11"),
    "out_route":(R,1,(6,0),(6,1),C,(19,50),8,"Rota 11 para Malie"),
}
ACTORS={
    "heal":(2,(6,2),(6,3),8,"Guia da trilha de bambus","NPC 01"),
    "siblings":(3,(13,6),(13,7),8,"Irmãos Alyssa e Sho","NPC 13"),
    "hayden":(4,(23,11),(22,11),6,"Pré-escolar Hayden","NPC_B2W2_Preschooler_Boy"),
    "alvaro":(5,(38,10),(39,10),4,"Faixa-preta Alvaro","trainer_BLACKBELT"),
    "clayton":(6,(49,11),(49,12),8,"Faixa-preta Clayton","trainer_BLACKBELT"),
    "end_guide":(7,(53,15),(53,16),8,"Guia do portão da Rota 12","NPC 01"),
}
ITEMS={
    8:("BIGMUSHROOM",(3,9),(3,10),8,False),
    9:("STARDUST",(11,10),(11,11),8,True),
   10:("STARDUST",(44,13),(43,13),6,True),
   11:("ALOLA_USUM_TM74",(26,12),(26,13),8,False),
   12:("TINYMUSHROOM",(29,8),(29,9),8,False),
   13:("STARPIECE",(30,7),(30,8),8,True),
   14:("QUICKBALL",(50,7),(50,8),8,False),
   15:("BIGMUSHROOM",(48,15),(48,14),2,False),
}
DAY=[("PARASECT",10),("LEDIAN",20),("PANCHAM",20),("TRUMBEAK",20),("KOMALA",30)]
NIGHT=[("SHIINOTIC",10),("ARIADOS",20),("PANCHAM",20),("TRUMBEAK",20),("KOMALA",30)]

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"];k="alola:usum:route_11"
    need([k2 for k2,v in rows.items() if v["id"]==R]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Route 11 owner or approved plan mismatch")
    j=json.loads(b)
    need(j["map_id"]==R and j["size"]==[56,22] and not j["functional_transfers"] and
         [(x["map_id"],x["tile"]) for x in j["visual_anchors"][:2]]==[(C,[6,0]),(6021,[55,15])],
         "Route 11 approved ports changed")
    need(all(sum(w for _,w in table)==100 and len({n for n,_ in table})==len(table) for table in (DAY,NIGHT)),
         "Route 11 encounter tables invalid")
    return j

def mount(raw,city,garden,reg,sheet,index,files):
    need(R not in index and "map6020.rxdata" not in {p.casefold() for p in files},"Route 11 ID occupied")
    c,g=loads(city),loads(garden)
    r=compile_map(source(raw,reg),sheet)
    old=dict(c.attrs["@events"]); base=layout(c); shape=layout(r)
    need(base[:2]==(94,52) and set(old)==set(range(1,7)) and set(g.attrs["@events"])==set(range(1,6)),
         "Route 11 requires Malie and Guzma scene")
    maps={C:c,R:r}
    for key,(mid,i,xy,_,dst,to,face,name) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+name,xy,dst,to,face,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,name,sprite) in ACTORS.items():
        add_new(r,{i:ev(i,"Alola V01: "+name,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)})
    for i,(item,xy,_,_,hidden) in ITEMS.items():
        add_new(r,{i:ev(i,"Alola V01: Rota 11 "+item,xy,[
            command(111,12,f"{MOD}.pickup?({i},:{item})".encode()),
            command(123,b"A",0,indent=1),command(412),command(0)
        ],"" if hidden else "AlolaV01ItemBallKanto",through=hidden,repeats=False)})
    def floor(m):
        return dry(m,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    fc,fg,fr=map(floor,(c,g,r))
    near=connected((6,1),fr)
    stands={meta[2] for meta in ACTORS.values()}|{meta[2] for meta in ITEMS.values()}|{(54,15)}
    need(stands<=near,"Route 11 actor/item placed outside connected terrain")
    w,h,l=shape
    grass={(x,y) for x,y in near if l[0][y*w+x] in (390,391) and l[1][y*w+x]==l[2][y*w+x]==0
           and masks(sheet,"@terrain_tags",l[0][y*w+x]) in (2,10)}
    need(len(grass)>50 and (9,7) in grass,"Route 11 encounters do not match approved grass")
    routes={
       "garden-return":(G,path((50,28),(37,61),fg)),
       "city-south":(C,path((51,34),(19,50),fc)),
       "route-guide":(R,path((6,1),(6,3),fr)),
       "route-grass":(R,path((6,3),(9,7),fr)),
       "route-mushroom":(R,path((9,7),(3,10),fr)),
       "route-siblings":(R,path((3,10),(13,7),fr)),
       "route-hayden":(R,path((13,7),(22,11),fr)),
       "route-alvaro":(R,path((22,11),(39,10),fr)),
       "route-clayton":(R,path((39,10),(49,12),fr)),
       "route-gate":(R,path((49,12),(53,16),fr)),
       "route-return":(R,path((53,16),(6,1),fr)),
    }
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and base==layout(c) and shape==layout(r) and
         all(c.attrs["@events"][i]==e for i,e in old.items()),"Route 11 changed the source art or prior events")
    return out,routes,grass
