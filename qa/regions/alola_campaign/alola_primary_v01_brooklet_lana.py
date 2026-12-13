"""Introduce Lana and two approved Lapras launches on Map6045 without repainting it."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID=6045
GREET,PAGER=(38,10),(36,20)
GREET_STAND,PAGER_STAND=(38,11),(36,21)
PIER2,LAKE2=(31,21),(30,21)
PIER3,LAKE3=(43,35),(42,35)
ACTORS={
    2:("Lana na ponte",GREET,"greet","NPC_USUM_Lana",False),
    3:("Lana registra Lapras",PAGER,"register","NPC_USUM_Lana",False),
    4:("Lapras no segundo lago",LAKE2,"launch_second","",True),
    5:("Lapras no terceiro lago",LAKE3,"launch_third","",True),
}


def mount(blob,sheet):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    w,h,layers=base=layout(m)
    need((w,h)==(58,48) and m.attrs["@tileset_id"]==sheet.attrs["@id"] and set(old)=={1},
         "Brooklet is not at the expected approved phase")
    floor=dry(m,sheet)
    for stand,lake in ((PIER2,LAKE2),(PIER3,LAKE3)):
        x,y=lake
        tags=[masks(sheet,"@terrain_tags",row[x+y*w]) for row in layers if row[x+y*w]]
        need(stand in floor and lake not in floor and tags==[7] and
             lake==(stand[0]-1,stand[1]),"Lapras launch no longer faces audited water")
    traversable=connected((55,8),floor-{GREET,PAGER})
    need({GREET_STAND,PAGER_STAND,PIER2,PIER3}<=traversable and (20,42) not in traversable,
         "Brooklet approach cut off or Totem sector joined early")
    add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,("BlueAlolaV01BrookletLana."+action).encode()),command(0)],
                      graphic,through=through,repeats=(i!=2))
               for i,(label,xy,action,graphic,through) in ACTORS.items()})
    steps={
      "bridge-to-lana":path((55,8),GREET_STAND,traversable),
      "lana-to-pager":path(GREET_STAND,PAGER_STAND,traversable),
      "pager-to-lana":path(PAGER_STAND,GREET_STAND,traversable),
      "pager-to-pier":path(PAGER_STAND,PIER2,traversable),
      "pier-to-pager":path(PIER2,PAGER_STAND,traversable),
      "pier-to-third":path(PIER2,PIER3,traversable),
    }
    out=serialize(m,extra_classes=CLASSES)
    check=loads(out)
    need(check==m and layout(check)==base and check.attrs["@events"][1]==old[1],
         "Lana stage changed approved tiles or Route 5 return")
    return out,steps
