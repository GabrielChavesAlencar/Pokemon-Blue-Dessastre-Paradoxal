"""Stage two owned Skull NPCs without changing the approved gallery or its doors."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

BANK=(20,15)
SPRITE="AlolaV01SkullGrunt"
ACTORS={
    4: ("Alola V01: Recruta de Verdant", (20,14), "challenge"),
    5: ("Alola V01: Segundo recruta de Verdant", (21,14), "companion"),
}

def mount(blob,sheet):
    gallery=loads(blob)
    geometry=layout(gallery)
    prior=dict(gallery.attrs["@events"])
    floor=dry(gallery,sheet)
    need(geometry[:2]==(36,29) and set(prior)=={1,2,3} and not gallery.attrs["@encounter_list"] and
         {BANK,(21,15),*(tile for _,tile,_ in ACTORS.values())}<=floor and
         all(geometry[2][0][15*36+x]==394 for x in range(6,20)),
         "Verdant Skull requires approved dry positions beside the guarded bridge")
    occupied={tile for _,tile,_ in ACTORS.values()}
    need(connected(BANK,floor)-occupied==connected(BANK,floor-occupied),
         "visible Skull NPCs would block part of the gallery")
    actors={}
    for eid,(name,tile,method) in ACTORS.items():
        blank=ev(eid,name,tile,[command(0)],through=True)
        visible=ev(eid,name,tile,[command(355,f"BlueAlolaV01VerdantSkull.{method}".encode("ascii")),command(0)],SPRITE)
        page=visible.attrs["@pages"][0]
        page.attrs["@condition"].attrs["@self_switch_valid"]=True
        blank.attrs["@pages"].append(page)
        actors[eid]=blank
    add_new(gallery,actors)
    blob_out=serialize(gallery,extra_classes=CLASSES)
    check=loads(blob_out)
    need(check==gallery and layout(check)==geometry and all(check.attrs["@events"][k]==e for k,e in prior.items()),
         "Verdant Skull changed earlier events, terrain or tiles")
    return blob_out
