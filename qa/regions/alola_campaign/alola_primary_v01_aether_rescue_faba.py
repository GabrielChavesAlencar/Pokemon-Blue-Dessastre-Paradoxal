"""Aether rescue pickups and the first 1F Faba confrontation, on owned maps."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherRescueFaba"
ITEMS={
    "candy":(10,(14,4),(14,5),"Rare Candy das docas"),
    "x_sp_atk":(11,(4,20),(4,21),"X Sp. Atk das docas"),
    "toxic":(12,(1,20),(1,21),"TM06 Toxic das docas"),
}
FABA="NPC_USUM_Aether_Foundation_Employee_Man"

def actor(i,at,label,action,sprite):
    v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{action}".encode()),command(0)],sprite,repeats=False)
    pages=v.attrs["@pages"]; empty=deepcopy(pages.pop())
    empty.attrs["@condition"].attrs["@self_switch_valid"]=False
    pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    pages.insert(0,empty)
    return v

def mount(dock_blob,hall_blob,t):
    d,h=loads(dock_blob),loads(hall_blob)
    dg,hg=layout(d),layout(h)
    de,he=dict(d.attrs["@events"]),dict(h.attrs["@events"])
    need(dg[:2]==(37,23) and hg[:2]==(38,54) and set(de)==set(range(1,10)) and set(he)==set(range(1,6)),
         "Faba needs the cleared second-visit dock and original 1F sector")
    for k,(i,at,stand,label) in ITEMS.items():
        add_new(d,{i:actor(i,at,label,f"pickup(:{k})","Object ball")})
    add_new(h,{6:actor(6,(19,20),"Faba impede a busca em 1F","faba",FABA)})
    df=dry(d,t)-{(v.attrs["@x"],v.attrs["@y"]) for i,v in de.items() if i!=2 and i!=3}-{row[1] for row in ITEMS.values()}
    hf=dry(h,t)-{(19,20),(19,13),(19,5)}
    routes={}; start=(16,7)
    for key,(_,at,stand,_) in ITEMS.items():
        need(at in dry(d,t),"Aether pickup positioned in a wall")
        routes[key]=path(start,stand,df)
        start=stand
    routes["lift"]=path(start,(16,7),df)
    routes["lab_lift"]=path((19,21),(19,6),hf)
    out=[serialize(m,extra_classes=CLASSES) for m in (d,h)]
    need(loads(out[0])==d and loads(out[1])==h and layout(d)==dg and layout(h)==hg and
         all(d.attrs["@events"][i]==v for i,v in de.items()) and all(h.attrs["@events"][i]==v for i,v in he.items()),
         "Faba or items changed an earlier route")
    return out[0],out[1],routes
