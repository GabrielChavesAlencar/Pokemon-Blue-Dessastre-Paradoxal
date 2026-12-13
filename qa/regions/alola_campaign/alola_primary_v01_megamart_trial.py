"""Approved abandoned Megamart sectors and the five trial interaction anchors."""
from copy import deepcopy
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,I=6066,6104
MOD="BlueAlolaV01MegamartTrial"
PIN="91b329e9862fd42b837d5548c623ec5e323d4156c723e3562d49eaa17981a038"
ATLAS="a8a6876f9693d174dfd879cdb0d2e04267543538087f8e974ec86cdfddbe6865"
SECTOR_AT=[(0,0),(10,28)]
SHAPE=[36,44]
PORTS={
    "into_aisles":(M,2,(28,17),(28,18),I,(17,22),8,"Porta do Megamart"),
    "out_aisles":(I,1,(17,23),(17,22),M,(28,18),2,"Megamart para o pátio"),
    "into_back":(I,2,(18,3),(18,4),I,(17,42),8,"Prateleiras para sala do fundo"),
    "out_back":(I,3,(17,43),(17,42),I,(18,4),2,"Sala do fundo para prateleiras"),
}
ACTORS={
    "conveyor":(4,(22,18),(22,19),8,"Esteira com Gastly",""),
    "cart":(5,(5,10),(5,11),8,"Carrinho com Haunter",""),
    "dolls":(6,(21,6),(21,7),8,"Bonecas com Gengar",""),
    "illusion":(7,(19,4),(19,5),8,"A falsa Acerola","NPC 28"),
    "totem":(8,(17,36),(17,35),2,"Totem Mimikyu","Followers/MIMIKYU"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); rows=reg["maps"]
    for mid,key in ((M,"abandoned_thrifty_megamart"),(I,"abandoned_thrifty_megamart_interior")):
        k="alola:usum:"+key
        need([a for a,v in rows.items() if v["id"]==mid]==[k] and rows[k]["owner"]=="alola" and rows[k]["state"]=="reserved",
             "Megamart ID owner conflict")
    j=json.loads(b)
    need(sha256(b).hexdigest()==PIN and j["map_id"]==M and j["number"]==16 and not j["functional_transfers"] and
         [p["size"] for p in j["sectors"]]==[[36,24],[15,16]] and
         all(p["atlas_sha256"]==ATLAS for p in j["sectors"]),"Megamart approved rooms changed")
    return j["sectors"]

def build(parts,s):
    w,h=SHAPE
    need(masks(s,"@passages",425)&15==15,"Megamart fill must be solid")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (ox,oy),p in zip(SECTOR_AT,parts):
        sw,sh=p["size"]
        for y in range(sh):
            k=(y+oy)*w+ox
            for z,layer in enumerate(layers):
                layer[k:k+sw]=p["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":SHAPE,"layers":layers},s)

def mount(raw,exterior,reg,outs,inside,index,files):
    need(I not in index and f"map{I}.rxdata" not in {p.casefold() for p in files},"Megamart interior already occupied")
    ext=loads(exterior); old=dict(ext.attrs["@events"]); ext_geo=layout(ext)
    need(ext_geo[:2]==(58,45) and set(old)=={1,2} and (old[2].attrs["@x"],old[2].attrs["@y"])==(28,17),
         "Megamart needs its authentic Route 14 exterior door")
    inner=build(source(raw,reg),inside)
    maps={M:ext,I:inner}
    del ext.attrs["@events"][2]
    for key,(mid,i,xy,_,to,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,to,land,dir,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,label,sprite) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=(key!="illusion"))
        if key=="illusion":
            p=v.attrs["@pages"]
            empty=deepcopy(p[1])
            empty.attrs["@condition"].attrs["@self_switch_valid"]=False
            p[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            p.insert(0,empty)
        add_new(inner,{i:v})
    geometry=layout(inner)
    floor=dry(inner,inside)-{r[1] for r in ACTORS.values()}-{xy for m,_,xy,*_ in PORTS.values() if m==I}
    aisles=connected((17,22),floor)
    back=connected((17,42),floor)
    need(not aisles.intersection(back) and {(28,18)}<=dry(ext,outs) and
         {(18,4),*(v[2] for k,v in ACTORS.items() if k!="totem")}<=aisles and ACTORS["totem"][2] in back,
         "Megamart back room physically connected too early or approved events unreachable")
    walks={}
    for k,p,q in [
        ("conveyor",(17,22),(22,19)),("cart",(22,19),(5,11)),("dolls",(5,11),(21,7)),
        ("illusion",(21,7),(19,5)),("inner-door",(19,5),(18,4)),
        ("outer-return",(18,4),(17,22)),("totem",(17,42),(17,35)),
        ("back-return",(17,35),(17,42)),
    ]:
        walks[k]=path(p,q,floor)
    encoded={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(blob)==maps[i] for i,blob in encoded.items()) and layout(inner)==geometry and
         layout(ext)==ext_geo and ext.attrs["@events"][1]==old[1],"Megamart art or earlier doorstep changed")
    return encoded,walks
