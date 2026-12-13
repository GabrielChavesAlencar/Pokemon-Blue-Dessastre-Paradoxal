"""Existing mansion owner with two QA children for its incompatible approved tilesets."""
import json
from hashlib import sha256
from alola_primary_v01_aether_visit import ART,ATLAS
from alola_primary_v01_aether_garden import OWNER
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,FOYER,CHAMBER=6091,6106,6107
ATLAS_MANSION="a8a6876f9693d174dfd879cdb0d2e04267543538087f8e974ec86cdfddbe6865"
MOD="BlueAlolaV01AetherMansion"
CHILDREN=[
    ("alola:usum:aether_mansion_foyer",FOYER,"alola:aether:qa-child-of-6091:approved-mansion-foyer-v01"),
    ("alola:usum:aether_mansion_chamber",CHAMBER,"alola:aether:qa-child-of-6091:approved-mansion-chamber-v01"),
]
ACT=(3,(12,11),(12,12),"Recon na mansão de Lusamine","AlolaV01KukuiKanto")

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    for key,mid in [(OWNER,M),*((k,i) for k,i,_ in CHILDREN)]:
        need([k for k,v in r.items() if v["id"]==mid]==[key] and r[key]["owner"]=="alola" and r[key]["state"]=="reserved",
             "Aether mansion has a conflicting central owner")
    for key,_,proof in CHILDREN:
        need(proof in r[key]["history"][-1],"the child slot must retain parent 6091 proof")
    need(sha256(b).hexdigest()==ART,"Aether approved mansion source was changed")
    j=json.loads(b);a=j["sectors"][-2:]
    need(j["number"]==24 and M in j["map_id"] and not j["functional_transfers"] and [s["size"] for s in a]==[[24,20],[28,20]]
         and [s["atlas_sha256"] for s in a]==[ATLAS_MANSION,ATLAS] and
         [[q["tile"] for q in s["anchors"]] for s in a]==[[[12,18],[12,11],[12,8]],[[14,18],[14,12],[14,7]]],
         "mansion child geometry is not identical to the reviewed sectors")
    return a

def mount(raw,reg,foyer_tile,chamber_tile,outside,index,files,yard_blob):
    need(all(mid not in index and f"map{mid}.rxdata" not in {p.casefold() for p in files} for mid in (FOYER,CHAMBER)),
         "mansion child would replace a live map")
    yard=loads(yard_blob); g=layout(yard); old=dict(yard.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,9)) and {(26,10),(26,11)}<=dry(yard,outside),
         "mansion needs the existing route to Guzma at the approved exterior entrance")
    f,c=source(raw,reg); f=compile_map(f,foyer_tile); c=compile_map(c,chamber_tile)
    def link(i,label,at,dest,land,face,key):
        return portal(i,"Alola V01: "+label,at,dest,land,face,f"{MOD}.cross?(:{key})")
    add_new(yard,{9:link(9,"Jardins para mansão de Lusamine",(26,10),FOYER,(12,17),8,"into_foyer")})
    i,xy,stand,label,sprite=ACT
    a=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.recon".encode()),command(0)],sprite,repeats=False)
    a.attrs["@pages"][1].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
    add_new(f,{1:link(1,"Mansão de Lusamine para jardins",(12,18),M,(26,11),2,"into_garden"),
               2:link(2,"Vestíbulo para câmara de Lusamine",(12,8),CHAMBER,(14,17),8,"into_chamber"),
               3:a})
    add_new(c,{1:link(1,"Câmara para vestíbulo da mansão",(14,18),FOYER,(12,9),2,"into_lobby")})
    d=dry(f,foyer_tile)-{(12,18),(12,8),xy}; dc=dry(c,chamber_tile)
    legs={"recon":path((12,17),stand,d),"chamber":path(stand,(12,9),d),
          "lobby_back":path((12,9),(12,17),d),"chamber_floor":path((14,17),(14,12),dc-{(14,18)})}
    dest=(yard,f,c);o=[serialize(m,extra_classes=CLASSES) for m in dest]
    need([loads(b) for b in o]==list(dest) and layout(yard)==g and all(yard.attrs["@events"][k]==v for k,v in old.items()),
         "Aether mansion changed the approved garden artworks or existing events")
    return o,legs
