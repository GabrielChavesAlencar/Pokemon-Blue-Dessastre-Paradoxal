"""Extend only the approved Lab exit to show the post-Rotom eclipse in QA."""
from alola_primary_v01_lab import (
    LAB_DOOR, LAB_EXIT_STAND, OUTSIDE_STAND, ROUTE, DOOR_MARKER,
)
from alola_primary_v01_opening import command, layout, need
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads, text
from stage import serialize

ARM=b"BlueAlolaV01Eclipse.arm"
SCENE=b"BlueAlolaV01Eclipse.after_exit"

def wire_eclipse_lab(blob):
    m=loads(blob)
    geometry=layout(m)
    events=m.attrs["@events"]
    need(geometry[:2]==(20,16) and sorted(events)==[1,2],"wrong lab to wire eclipse")
    d=events[1]
    p=d.attrs["@pages"][0].attrs
    g=p["@graphic"].attrs
    evcmd=p["@list"]
    need((d.attrs["@x"],d.attrs["@y"])==LAB_DOOR and
         (p["@trigger"],p["@through"],text(g["@character_name"]),g["@opacity"])==(0,False,DOOR_MARKER,0)
         and [x.attrs["@code"] for x in evcmd]==[201,0] and
         evcmd[0].attrs["@parameters"]==[0,ROUTE,*OUTSIDE_STAND,2,0] and
         evcmd[1].attrs["@parameters"]==[],"unexpected native lab exit revision")
    p["@list"]=[command(355,ARM),evcmd[0],command(355,SCENE),evcmd[1]]
    raw=serialize(m,extra_classes=CLASSES)
    check=loads(raw)
    need(check==m and layout(check)==geometry and check.attrs["@events"][2]==events[2],
         "eclipse modified physical lab or Kukui")
    return raw
