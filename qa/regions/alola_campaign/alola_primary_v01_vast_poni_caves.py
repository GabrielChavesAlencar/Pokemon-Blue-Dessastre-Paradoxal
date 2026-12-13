"""Mount the reviewed low/high galleries in a single, isolated canyon child."""
import json
from hashlib import sha256
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,connected,dry,layout,masks,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6109,"alola:usum:vast_poni_canyon_caves"
PARENT="alola:usum:vast_poni_canyon"
EVIDENCE="alola:canyon:qa-child-of-6079:approved-two-galleries-and-trial-v01"
ART="3a2cc2bfef91cf535010a8f7f73de1e861f70a697178822525a3ef1aa7b6b638"
ATLAS="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
S=(34,81)
MOD="BlueAlolaV01VastPoniCaves"
PORTS={
    "first_in":(6079,5,(16,28),(16,29),6109,(5,20),8,"Setor baixo para primeira galeria"),
    "first_back":(6109,1,(5,21),(5,20),6079,(16,29),2,"Primeira galeria para setor baixo"),
    "first_exit":(6109,2,(27,10),(27,11),6079,(14,18),6,"Primeira galeria para patamar intermediário"),
    "first_return":(6079,6,(14,18),(15,18),6109,(27,11),2,"Patamar intermediário para primeira galeria"),
    "second_in":(6079,7,(15,18),(14,18),6109,(4,41),8,"Patamar intermediário para segunda galeria"),
    "second_back":(6109,3,(4,40),(4,41),6079,(15,18),4,"Segunda galeria para patamar intermediário"),
    "second_exit":(6109,4,(28,33),(28,34),6079,(37,30),2,"Segunda galeria para patamar superior"),
    "second_return":(6079,8,(37,31),(37,30),6109,(28,34),2,"Patamar superior para segunda galeria"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    for k,i in [(OWNER,M),(PARENT,6079)]:
        need([name for name,v in r.items() if v["id"]==i]==[k] and r[k]["owner"]=="alola" and r[k]["state"]=="reserved",
             "Vast Poni canyon child or exterior owner conflict")
    need(sha256(b).hexdigest()==ART and EVIDENCE in r[OWNER]["history"][-1],"Vast Poni approved caves changed")
    j=json.loads(b); a=j["sectors"]
    need(j["map_id"]==6079 and j["number"]==22 and not j["functional_transfers"] and
         [s["size"] for s in a]==[[32,23],[34,25],[29,27]] and all(s["atlas_sha256"]==ATLAS for s in a),
         "Vast Poni gallery matrix shape or palette mismatch")
    return a

def compose(a,t):
    need(masks(t,"@passages",425)&15==15 and masks(t,"@terrain_tags",425)==0,"canyon sector buffer must block movement")
    w,h=S
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for offset,s in zip((0,26,54),a):
        sw,sh=s["size"]
        for z in range(3):
            for y in range(sh):
                b=(offset+y)*w
                layers[z][b:b+sw]=s["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":[w,h],"layers":layers},t)

def mount(raw,reg,inside,outside,index,files,exterior):
    need(M not in index and f"map{M}.rxdata" not in {p.casefold() for p in files},"Vast Poni cave child can't replace an active map")
    ext=loads(exterior);g=layout(ext);old=dict(ext.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2,3,4},"Vast Poni cave chain requires original Hapu, Recon and Lillie")
    inn=compose(source(raw,reg),inside); all_maps={6079:ext,6109:inn}
    d={6079:dry(ext,outside),6109:dry(inn,inside)}
    for k,(mid,i,tile,at,to,where,face,label) in PORTS.items():
        need({tile,at}<=d[mid] and where in d[to],"Vast Poni cave portal uses a blocked location")
        add_new(all_maps[mid],{i:portal(i,"Alola V01: "+label,tile,to,where,face,f"{MOD}.cross?(:{k})")})
    f=d[6109]-{(e.attrs["@x"],e.attrs["@y"]) for e in inn.attrs["@events"].values()}
    components=[connected(x,f) for x in [(5,20),(4,41),(14,78)]]
    need(not any(components[i]&components[j] for i,j in ((0,1),(0,2),(1,2))) and
         connected((14,18),d[6079])=={(14,18),(15,18)},"canyon galleries/trial are not physically isolated")
    outside_floor=d[6079]-{(e.attrs["@x"],e.attrs["@y"]) for e in ext.attrs["@events"].values()}
    legs={"outside_first":path((15,29),(16,29),outside_floor),"first":path((5,20),(27,11),f),
          "second":path((4,41),(28,34),f),
          "upper":path((37,30),(43,6),outside_floor)}
    a,b=serialize(ext,extra_classes=CLASSES),serialize(inn,extra_classes=CLASSES)
    need(loads(a)==ext and loads(b)==inn and layout(ext)==g and all(ext.attrs["@events"][i]==v for i,v in old.items()),
         "Vast Poni caves changed preexisting exterior events")
    return a,b,legs
