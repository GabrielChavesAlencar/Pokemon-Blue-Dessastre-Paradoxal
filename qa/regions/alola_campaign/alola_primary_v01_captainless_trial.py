"""Wire approved Dragon's Den without opening the altar before Dragonium Z."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01CaptainlessTrial"
ACTORS={
    "tablet":(7,(13,77),(13,78),"Placa da prova sem capitão",""),
    "jangmo":(8,(14,71),(14,72),"Emboscada de Jangmo-o",""),
    "hakamo":(9,(14,67),(14,68),"Emboscada de Hakamo-o",""),
    "pedestal":(10,(14,63),(14,64),"Pedestal de Dragonium Z",""),
}
def mount(ext,interior,inside,outside):
    a=loads(ext);b=loads(interior);g,h=layout(a),layout(b)
    oa,ob=dict(a.attrs["@events"]),dict(b.attrs["@events"])
    need(g[:2]==(52,43) and h[:2]==(34,81) and set(oa)==set(range(1,15)) and set(ob)==set(range(1,5)),
         "Captainless trial requires all galleries and the final canyon valley")
    d,di=dry(a,outside),dry(b,inside)
    need({(43,5),(43,6)}<=d and {(14,78),(14,79),(14,55),(14,56)}<=di,
         "Dragon's Den does not match its approved gates")
    add_new(a,{15:portal(15,"Alola V01: Vale final para Dragon’s Den",(43,5),6109,(14,78),8,f"{MOD}.cross?(:into_trial)")})
    add_new(b,{6:portal(6,"Alola V01: Dragon’s Den para vale final",(14,79),6079,(43,6),2,f"{MOD}.cross?(:out_trial)")})
    for tag,(i,xy,st,label,sprite) in ACTORS.items():
        need({xy,st}<=di,"Captainless trial actor not using a passable location")
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{tag}".encode()),command(0)],sprite,repeats=tag not in {"jangmo","hakamo"})
        if tag in {"jangmo","hakamo"}:
            v.attrs["@pages"][0].attrs["@trigger"]=1
        add_new(b,{i:v})
    f=di-{(e.attrs["@x"],e.attrs["@y"]) for e in b.attrs["@events"].values()}
    start=(14,78);leg={}
    for tag,(_,_,st,_,_) in ACTORS.items():
        leg[tag]=path(start,st,f);start=st
    leg["end"]=path(start,(14,56),f-{(14,55)})
    aa,bb=serialize(a,extra_classes=CLASSES),serialize(b,extra_classes=CLASSES)
    need(loads(aa)==a and loads(bb)==b and layout(a)==g and layout(b)==h and
         all(a.attrs["@events"][k]==v for k,v in oa.items()) and all(b.attrs["@events"][k]==v for k,v in ob.items()),
         "Dragon's Den cannot replace the approved canyon artwork")
    return aa,bb,leg
