"""Bind Lush Jungle's approved A/B/D sectors with authored ingredient choices."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MAP=6048
SCRIPT="BlueAlolaV01LushForage"
GATES={
    "into_berry":(3,(6,31),(7,31),(18,15),4,"Central para área de Mago"),
    "out_berry":(4,(19,15),(18,15),(7,31),6,"Área de Mago para central"),
    "into_honey":(5,(15,23),(15,24),(36,16),8,"Central para área de mel"),
    "out_honey":(6,(36,17),(36,16),(15,24),2,"Área de mel para central"),
    "into_root":(7,(32,33),(32,34),(41,30),6,"Central para área de raízes"),
    "out_root":(8,(40,30),(41,30),(32,34),2,"Área de raízes para central"),
}
OPTIONS={
    9:("mago_clear",(14,14),(14,15),"berrytree_MAGOBERRY"),
    10:("mago_fomantis",(16,14),(16,15),"berrytree_MAGOBERRY"),
    11:("honey_clear",(38,11),(38,12),"AlolaV01ItemBallKanto"),
    12:("honey_comfey",(40,11),(40,12),"AlolaV01ItemBallKanto"),
    13:("honey_fomantis",(42,11),(42,12),"AlolaV01ItemBallKanto"),
    14:("root_clear",(46,28),(46,29),"AlolaV01ItemBallKanto"),
    15:("root_sudowoodo",(48,28),(48,29),"object_SUDOWOODO"),
}

def mount(blob,sheet):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    geom=layout(m)
    need(geom[:2]==(72,52) and set(old)=={1,2} and m.attrs["@tileset_id"]==sheet.attrs["@id"],
         "Forage stage must follow the Lush Jungle approach")
    region=dry(m,sheet)
    spots={t[1] for t in GATES.values()}|{t[1] for t in OPTIONS.values()}|{(16,48)}
    floor=region-spots
    central,berry,honey,root=[connected(p,floor) for p in [(16,49),(18,15),(36,16),(41,30)]]
    need({(7,31),(15,24),(32,34)}<=central and {OPTIONS[i][2] for i in (9,10)}<=berry and
         {OPTIONS[i][2] for i in (11,12,13)}<=honey and {OPTIONS[i][2] for i in (14,15)}<=root and
         all(not a.intersection(b) for i,a in enumerate([central,berry,honey,root]) for b in [central,berry,honey,root][i+1:]),
         "Lush Jungle ingredients or sector barriers differ from approved artwork")
    changes={i:portal(i,"Alola V01: "+name,xy,MAP,dest,face,f"{SCRIPT}.{key}?")
             for key,(i,xy,_,dest,face,name) in GATES.items()}
    for n,(key,xy,_,sprite) in OPTIONS.items():
        changes[n]=ev(n,"Alola V01: Coleta "+key,xy,[command(355,f"{SCRIPT}.{key}".encode()),command(0)],sprite)
        if sprite=="berrytree_MAGOBERRY":
            changes[n].attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=8
    add_new(m,changes)
    buf=serialize(m,extra_classes=CLASSES)
    need(loads(buf)==m and geom==layout(m) and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "Lush Jungle foraging changed approved art or approach")
    walks={}
    cur=(16,49)
    for label,in_pos,at,out_pos in [
        ("mago",(7,31),(16,15),(18,15)),
        ("mel",(15,24),(38,12),(36,16)),
        ("raiz",(32,34),(46,29),(41,30)),
    ]:
        walks[label+"-go"]=path(cur,in_pos,floor)
        walks[label+"-gather"]=path(out_pos,at,floor)
        walks[label+"-back"]=path(at,out_pos,floor)
        cur=in_pos
    walks["mallow-return"]=path(cur,(16,49),floor)
    return buf,walks
