"""Add only the scripted boss at the authenticated Megalo Tower platform."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_megalo_tower import SHAPE
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

M=6093
ID,AT,ST=4,(15,42),(15,43)
LABEL="Alola V01: Ultra Necrozma na plataforma"
ART="Followers/NECROZMA"

def mount(tower,tiles):
    a=loads(tower); base=layout(a)
    old=dict(a.attrs["@events"])
    need(base[:2]==SHAPE and set(old)=={1,2,3} and {AT,ST}<=dry(a,tiles),
         "Ultra Necrozma requires the actual tower elevator and upper landing")
    actor=ev(ID,LABEL,AT,[command(355,b"BlueAlolaV01UltraNecrozma.challenge"),command(0)],ART)
    actor.attrs["@pages"].append(page(actor,"","A"))
    add_new(a,{ID:actor})
    blob=serialize(a,extra_classes=CLASSES)
    need(loads(blob)==a and layout(a)==base and all(a.attrs["@events"][i]==v for i,v in old.items()),
         "Ultra Necrozma changed the approved tower or elevators")
    return blob
