"""Bind Ilima's offer and both pre-Totem gates without modifying approved geometry."""
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_route2_center_hau import ID as HAU,STAND as HAU_STAND
from alola_primary_v01_verdant_gallery import R_EDGE,R_STAND,V_EDGE,V_STAND,MAP
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=27
ILIMA=(37,7)
SPRITE="AlolaV01KukuiKanto"
NAME="Alola V01: Ilima diante de Verdant"
CALL=b"BlueAlolaV01VerdantOffer.interact"

def gate(events,number,tile,old,new):
    e=events[number]
    pages=e.attrs["@pages"]
    lst=pages[0].attrs["@list"]
    need((e.attrs["@x"],e.attrs["@y"])==tile and len(pages)==1 and
         [c.attrs["@code"] for c in lst]==[111,201,412,0] and
         lst[0].attrs["@parameters"]==[12,("BlueAlolaV01VerdantGallery."+old+"?").encode("ascii")],
         "Ilima only secures the two proven gallery portals")
    lst[0].attrs["@parameters"]=[12,("BlueAlolaV01VerdantOffer."+new+"?").encode("ascii")]

def mount(r_blob,c_blob,r_sheet,c_sheet):
    route,cave=[loads(x) for x in (r_blob,c_blob)]
    rg,cg=[layout(x) for x in (route,cave)]
    re,ce=[x.attrs["@events"] for x in (route,cave)]
    need(rg[:2]==(40,36) and cg[:2]==(36,29) and set(re)=={1,20,21,22,23,24,25,HAU} and
         set(ce)=={1} and not cave.attrs["@encounter_list"],"Ilima requires the proved Route 2 and gallery")
    oldr,oldc=deepcopy(re),deepcopy(ce)
    used={(e.attrs["@x"],e.attrs["@y"]) for e in re.values()}
    rf=dry(route,r_sheet)-used
    cf=dry(cave,c_sheet)
    need({ILIMA,HAU_STAND,R_STAND}<=rf and V_STAND in cf and ILIMA not in used,
         "Ilima must stand clear of the existing cave approach")
    leg=path(HAU_STAND,R_STAND,rf-{ILIMA})
    need(0<len(leg)<=40,"Ilima approach has no tested dry candidate")
    gate(re,25,R_EDGE,"can_enter","can_enter")
    gate(ce,1,V_EDGE,"can_return","can_return")
    add_new(route,{ID:ev(ID,NAME,ILIMA,[command(355,CALL),command(0)],SPRITE)})
    out=[serialize(x,extra_classes=CLASSES) for x in (route,cave)]
    r2,c2=[loads(x) for x in out]
    need(r2==route and c2==cave and layout(r2)==rg and layout(c2)==cg and
         all(re[i]==oldr[i] for i in oldr if i!=25),"Ilima overwrote an approved map or unrelated event")
    for current,old,idx in ((re,oldr,25),(ce,oldc,1)):
        patched=deepcopy(current[idx])
        patched.attrs["@pages"][0].attrs["@list"][0]=old[idx].attrs["@pages"][0].attrs["@list"][0]
        need(patched==old[idx],"trial portal changes must be restricted to their condition")
    return out[0],out[1],leg
