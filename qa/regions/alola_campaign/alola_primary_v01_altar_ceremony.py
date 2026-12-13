"""Bind the approved altar, both edition ceremonies and the sole canyon return."""
from copy import deepcopy
from hashlib import sha256
import json
from alola_primary_v01_aether_garden import ATLAS as OUT_ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6080,"alola:usum:version_altar"
ART="9791d16a04e6e68f37e820064691b105098f4bca5312a60f927e45d157227840"
MOD="BlueAlolaV01AltarCeremony"
ACTORS={
    "lillie":(2,(29,11),(29,12),"Lillie na plataforma oposta","AlolaV01LillieKanto"),
    "flute":(3,(23,11),(23,12),"Lugar da flauta na plataforma oeste",""),
    "nebby":(4,(26,10),(26,11),"Nebby entre as duas plataformas","Followers/COSMOEM"),
    "necrozma":(5,(26,9),(26,10),"Necrozma fundido no altar","Followers/NECROZMA_1"),
    "recon":(6,(30,10),(30,11),"Esquadrão Ultra junto ao altar","AlolaV01KukuiKanto"),
    "lusamine":(7,(24,9),(24,10),"Lusamine regressa da fenda","NPC_USUM_Lusamine"),
    "guzma":(8,(22,9),(22,10),"Guzma regressa da fenda","AlolaV01SkullGrunt"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==M]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Alola altar owner mismatch")
    need(sha256(b).hexdigest()==ART,"approved altar art changed")
    j=json.loads(b)
    need(j["map_id"]==M and j["size"]==[52,43] and j["tileset_sha256"]==OUT_ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[26,42],[26,21],[26,11]],"Alola altar source anchors changed")
    return j

def page(v,sprite,key):
    x=deepcopy(v.attrs["@pages"][0]); x.attrs["@graphic"].attrs["@character_name"]=sprite.encode()
    x.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":key.encode()})
    if not sprite:
        x.attrs["@through"]=True
        x.attrs["@list"]=[command(0)]
    return x

def mount(raw,reg,inside,outside,index,files,trial):
    need(M not in index and f"map{M}.rxdata" not in {x.casefold() for x in files},
         "altar cannot replace an installed Map6080")
    past=loads(trial);g=layout(past);old=dict(past.attrs["@events"])
    need(g[:2]==(34,81) and set(old)=={1,2,3,4,6,7,8,9,10} and {(14,55),(14,56)}<=dry(past,inside),
         "altar requires the real northern trial gate")
    a=compile_map(source(raw,reg),outside)
    add_new(past,{11:portal(11,"Alola V01: Dragon’s Den para altar",(14,55),M,(26,40),8,f"{MOD}.cross?(:into_altar)")})
    add_new(a,{1:portal(1,"Alola V01: Altar para Dragon’s Den",(26,41),6109,(14,56),2,f"{MOD}.cross?(:into_trial)")})
    d=dry(a,outside)
    for k,(i,at,st,label,sprite) in ACTORS.items():
        need({at,st}<=d,"altar actors need the actual dry platform")
        e=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{k}".encode()),command(0)],sprite,through=k=="nebby")
        pages=e.attrs["@pages"]
        if k=="nebby":
            pages.extend([page(e,"Followers/SOLGALEO","A"),page(e,"Followers/LUNALA","B"),page(e,"","D")])
        elif k in {"necrozma","recon","lusamine","guzma"}:
            base=page(e,"","A"); base.attrs["@condition"].attrs["@self_switch_valid"]=False
            pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            if k=="necrozma":
                pages.extend([page(e,"Followers/NECROZMA_2","C"),page(e,"","D")])
            pages.insert(0,base)
        add_new(a,{i:e})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for i,e in a.attrs["@events"].items() if i!=4}
    routes={"lillie":path((26,40),(29,12),f),"flute":path((29,12),(23,12),f),
            "fused":path((23,12),(26,10),f),"recon":path((26,10),(30,11),f),
            "back":path((30,11),(26,40),f)}
    q,r=serialize(past,extra_classes=CLASSES),serialize(a,extra_classes=CLASSES)
    need(loads(q)==past and loads(r)==a and layout(past)==g and all(past.attrs["@events"][i]==v for i,v in old.items()),
         "altar cannot rewrite approved Dragon’s Den or trial events")
    return q,r,routes
