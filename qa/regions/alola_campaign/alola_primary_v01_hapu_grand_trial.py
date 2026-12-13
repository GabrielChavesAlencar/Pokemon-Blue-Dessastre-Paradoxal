"""The second Exeggutor Island visit: Hapu beside the already empty flute pedestal."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(raw,t):
    a=loads(raw); g=layout(a); old=dict(a.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,9)) and (old[8].attrs["@x"],old[8].attrs["@y"])==(19,5),
         "Hapu Grand Trial needs the upper pedestal and original ferry")
    xy,st=(22,5),(22,6); i=9
    land=dry(a,t);need({xy,st}<=land,"Hapu must use the authentic upper plateau")
    e=ev(i,"Alola V01: Grande Prova de Hapu no patamar",
         xy,[command(355,b"BlueAlolaV01HapuGrandTrial.hapu"),command(0)],"NPC_USUM_HAPU")
    blank=page(e,"","A")
    blank.attrs["@condition"].attrs["@self_switch_valid"]=False
    e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    e.attrs["@pages"].insert(0,blank)
    add_new(a,{i:e})
    floor=land-{(s.attrs["@x"],s.attrs["@y"]) for s in a.attrs["@events"].values()}
    path((20,8),st,floor)
    b=serialize(a,extra_classes=CLASSES)
    need(loads(b)==a and layout(a)==g and all(a.attrs["@events"][i]==x for i,x in old.items()),
         "The Poni Grand Trial altered ferry, rescues, or flute")
    return b
