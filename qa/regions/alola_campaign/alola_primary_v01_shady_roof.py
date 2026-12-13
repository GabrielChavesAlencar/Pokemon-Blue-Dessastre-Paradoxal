"""Bind the real USUM-style balcony/roof between upper house and Guzma's room."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

S,R=6070,6105
MOD="BlueAlolaV01ShadyRoof"
PIN="f801032c6349d14a2503bc954441c5411638d10af2f22d58348ef5a7308677eb"
PORTS={
    "into_roof":(S,8,(29,42),(29,41),R,(10,12),2,"Andar superior para varanda"),
    "out_roof":(R,1,(10,11),(10,12),S,(29,41),8,"Varanda para andar superior"),
    "into_lair":(R,2,(34,8),(34,9),S,(16,65),8,"Janela para o quarto de Guzma"),
    "out_lair":(S,9,(16,66),(16,65),R,(34,9),2,"Quarto de Guzma para telhado"),
}
GUARD=(30,15)
ROPE=(38,14)
ACTORS={
    "roof_guard":(R,3,GUARD,(30,14),2,"Recruta no telhado","NPC_USUM_Skull_Grunt_Woman"),
    "lair_guard_left":(S,10,(14,63),(14,64),8,"Recruta junto ao quarto de Guzma","NPC_USUM_Skull_Grunt_Man"),
    "lair_guard_right":(S,11,(18,63),(18,64),8,"Recruta à direita do quarto","NPC_USUM_Skull_Grunt_Man"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");rows=reg["maps"];k="alola:usum:shady_house_roof"
    need([x for x,v in rows.items() if v["id"]==R]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Shady roof art or child ownership mismatch")
    j=json.loads(b)
    need(j["map_id"]==R and j["parent_id"]==S and j["size"]==[44,21] and
         j["edition_base"]=="USUM" and not j["functional_transfers"],"invalid Shady roof shape or edition")
    return j

def mount(raw,shady,reg,outside,inside,index,files):
    need(R not in index and "map6105.rxdata" not in {p.casefold() for p in files},"Shady roof ID occupied")
    house=loads(shady);old=dict(house.attrs["@events"]);g=layout(house)
    need(g[:2]==(34,67) and set(old)==set(range(1,8)) and (old[7].attrs["@x"],old[7].attrs["@y"])==(28,42),
         "Shady roof may only attach to the authenticated USUM quiz")
    roof=compile_map(source(raw,reg),outside)
    maps={S:house,R:roof}
    for key,(mid,id,xy,_,dst,land,d,label) in PORTS.items():
        add_new(maps[mid],{id:portal(id,"Alola V01: "+label,xy,dst,land,d,f"{MOD}.{key}?")})
    for key,(m,i,at,_,_,label,sprite) in ACTORS.items():
        add_new(maps[m],{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)})
    add_new(roof,{4:ev(4,"Alola V01: Escape Rope no telhado",ROPE,
        [command(111,12,b"pbItemBall(:ESCAPEROPE)"),command(123,b"A",0,indent=1),command(412),command(0)],
        "AlolaV01ItemBallKanto",repeats=False)})
    def floor(mid,t):
        m=maps[mid]
        return dry(m,t)-{(v.attrs["@x"],v.attrs["@y"]) for v in m.attrs["@events"].values()}
    indoor,sky=floor(S,inside),floor(R,outside)
    cut={(21,14),(21,15)}
    need((29,41) in connected((28,41),indoor) and (16,57) in connected((16,65),indoor) and
         (16,65) not in connected((28,41),indoor),"new roof links Guzma room by an inland shortcut")
    need({(34,9),(30,14),(37,14)}<=connected((10,12),sky) and
         (34,9) not in connected((10,12),sky-cut),"roof must use the actual bridge, not a terrain leak")
    legs={}
    for k,m,p,q in [
      ("upper-end",S,(28,41),(29,41)),("guard",R,(10,12),(30,14)),("rope",R,(30,14),(37,14)),
      ("window",R,(37,14),(34,9)),("roof-return",R,(34,9),(10,12)),("lair",S,(16,65),(16,57)),
    ]:
        legs[k]=(m,path(p,q,indoor if m==S else sky))
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(v)==maps[i] for i,v in out.items()) and layout(house)==g and
         all(house.attrs["@events"][id]==e for id,e in old.items()),"approved rooms changed while adding roof")
    return out,legs
