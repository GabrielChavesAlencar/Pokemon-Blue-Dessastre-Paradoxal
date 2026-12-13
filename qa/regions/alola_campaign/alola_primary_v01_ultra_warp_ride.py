"""Bind approved Ultra Megalopolis as the first white wormhole destination."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6092,"alola:usum:ultra_megalopolis"
ART="9c05f6b1d6fa1c62b4cb3277534ceeddede1feea59ce836cba1e65e5172045be"
MOD="BlueAlolaV01UltraWarpRide"
ACTORS={
    "host":(1,(26,31),(26,32),"Recon na praça de Ultra Megalopolis"),
    "companion":(2,(25,31),(25,32),"Companhia do Esquadrão Ultra"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==MID]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Ultra Megalopolis owner conflict")
    need(sha256(b).hexdigest()==ART,"approved Ultra Megalopolis art changed")
    j=json.loads(b)
    need(j["map_id"]==MID and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[26,42],[26,31],[26,10]],"Ultra Megalopolis source anchors changed")
    return j
def mount(raw,reg,t,index,files,altar):
    need(MID not in index and f"map{MID}.rxdata" not in {x.casefold() for x in files},"Ultra Megalopolis cannot overwrite another live map")
    m=loads(altar);g=layout(m)
    need(g[:2]==(52,43) and set(m.attrs["@events"])==set(range(1,9)),"Warp Ride requires Necrozma's own altar")
    n=compile_map(source(raw,reg),t);d=dry(n,t)
    for k,(i,at,st,label) in ACTORS.items():
        need({at,st}<=d,"Ultra Recon host does not stand on the approved plaza")
        add_new(n,{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{k}".encode()),command(0)],"AlolaV01KukuiKanto")})
    f=d-{a[1] for a in ACTORS.values()}
    routes={"plaza":path((26,41),(26,32),f),"tower":path((26,32),(26,11),f)}
    b=serialize(n,extra_classes=CLASSES)
    need(loads(b)==n,"compiled city changed the approved tiles")
    return b,routes
