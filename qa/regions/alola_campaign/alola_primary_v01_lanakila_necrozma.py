"""Separate optional base-form Necrozma from the mandatory Tower battle."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(data,tiles):
    m=loads(data); g=layout(m); old=dict(m.attrs["@events"])
    need(g[:2]==(39,103) and set(old)==set(range(1,7)),"Optional encounter needs the actual crater circuit")
    f=dry(m,tiles)
    for i,label,key,sprite,at,where in (
        (7,"Necrozma ferido na cratera","necrozma","Followers/NECROZMA",(13,53),(13,54)),
        (8,"Colress aguarda na cratera","colress","NPC_USUM_Colress",(17,53),(17,54)),
    ):
        need({at,where}<=f,"Crater encounter requires walkable ground")
        e=ev(i,"Alola V01: "+label,at,
            [command(355,f"BlueAlolaV01LanakilaNecrozma.{key}".encode()),command(0)],sprite)
        if i==7:
            e.attrs["@pages"].append(page(e,"","A"))
        else:
            empty=page(e,"","B")
            empty.attrs["@condition"].attrs["@self_switch_valid"]=False
            e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            e.attrs["@pages"].insert(0,empty)
        add_new(m,{i:e})
    obstacles={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    f-=obstacles
    path((13,67),(13,54),f);path((13,54),(17,54),f);path((13,67),(34,53),f)
    blob=serialize(m,extra_classes=CLASSES)
    need(loads(blob)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in old.items()),"Necrozma blocked the main climb")
    return blob
