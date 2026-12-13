"""Connect the approved city approach, tower elevator and boss platform."""
import json
from hashlib import sha256
from alola_primary_v01_aether_visit import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,connected,dry,layout,masks,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6093,"alola:usum:megalo_tower"
ART="63a74742c2c17007ddde3b87d6da0ea1d4a86ac75a40c3679ee6ae6909b8555d"
SHAPE=(31,49)
MOD="BlueAlolaV01MegaloTower"
PORTS={
    "into_tower":(6092,3,(26,10),(26,11),6093,(15,18),8,"Ultra Megalopolis para Megalo Tower"),
    "into_city":(6093,1,(15,19),(15,18),6092,(26,11),2,"Megalo Tower para Ultra Megalopolis"),
    "up":(6093,2,(15,5),(15,6),6093,(15,45),8,"Elevador de Megalo Tower para plataforma"),
    "down":(6093,3,(15,46),(15,45),6093,(15,6),2,"Plataforma para elevador de Megalo Tower"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==M]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Megalo Tower MapID ownership conflict")
    need(sha256(b).hexdigest()==ART,"Megalo Tower approved art changed")
    a=json.loads(b)
    need(a["number"]==25 and a["map_id"]==M and not a["functional_transfers"] and [s["size"] for s in a["sectors"]]==[[20,21],[29,24]]
         and all(s["atlas_sha256"]==ATLAS for s in a["sectors"]),"Megalo tower approved sectors or atlas changed")
    return a["sectors"]
def compose(s,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"tower floors require a physical divider")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),g in zip([(5,0),(1,24)],s):
        sw,sh=g["size"]
        for z in range(3):
            for y in range(sh):
                p=(y+dy)*w+dx
                layers[z][p:p+sw]=g["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":[w,h],"layers":layers},t)
def mount(raw,reg,inside,outside,index,files,city):
    need(M not in index and f"map{M}.rxdata" not in {x.casefold() for x in files},"Megalo Tower cannot overwrite a live map")
    a=loads(city);g=layout(a);old=dict(a.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2},"Megalo tower needs the first white portal landing and plaza hosts")
    b=compose(source(raw,reg),inside)
    m={6092:a,6093:b};d={6092:dry(a,outside),6093:dry(b,inside)}
    for k,(mid,i,at,stand,target,land,face,label) in PORTS.items():
        need({at,stand}<=d[mid] and land in d[target],"Megalo tower link touches a wall")
        add_new(m[mid],{i:portal(i,"Alola V01: "+label,at,target,land,face,f"{MOD}.cross?(:{k})")})
    f=d[6093]-{(15,19),(15,5),(15,46)}
    need(not connected((15,18),f)&connected((15,45),f),"Megalo floors have a walk-around")
    steps={"elevator":path((15,18),(15,6),f),"platform":path((15,45),(15,43),f),
           "from_platform":path((15,43),(15,45),f),"from_elevator":path((15,6),(15,18),f)}
    ca,cb=serialize(a,extra_classes=CLASSES),serialize(b,extra_classes=CLASSES)
    need(loads(ca)==a and loads(cb)==b and layout(a)==g and all(a.attrs["@events"][i]==v for i,v in old.items()),
         "Megalo tower changed the approved city or Recon")
    return ca,cb,steps
