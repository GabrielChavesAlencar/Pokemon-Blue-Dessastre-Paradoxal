"""Compile selected approved Wyndon, Rose Tower and Energy Plant drawings.

Native-format geometry remains detached: no map ids, stadium actor, private
hotel door, elevator transitions, new Hall room or campaign flag are activated.
"""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as prior

PINS={
    "24-wyndon-estadio-saguao-v1":(0,"f0f0b8509c0db67059e72083ac662a2bfdd0a255","c5dfae8b429ce8c29821d3c26bb55fa40ff3638a",(36,24)),
    "24-wyndon-estadio-vestiario-v1":(1,"b481e31b3d27d7c51e808524ba34a72e9976111d","c6a2882453d2b8548eb79977c88727550da23ec8",(26,18)),
    "24-wyndon-estadio-arena-v1":(2,"59c03bc7e8a07e0852bc259eb6fe750dc75ab7ee","bc314b2b17e9915d842214abe16b85786f08e0e8",(48,30)),
    "27-rose-tower-elevador-v1":(3,"4d58d3e8f187d5faa486abf6adc78c7f1db73bdf","add715fb7e616b791f694e6632aa33d5c811f71f",(30,15)),
    "27-rose-tower-oleana-v1":(4,"ad8f946a41e167f625efcfe16d03ed1d46e3dc78","2c9374d7e1e64d137b2b45bb99001d85bdde1d9c",(34,23)),
    "28-hammerlocke-usina-rose-v1":(5,"46d2737d91cc58babdf87b0d050ff42d67ef9609","17019710d2652e603daed42dd310a4671fc69781",(36,24)),
}
def box(x0,y0,x1,y1):
    return {(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)}

def authored(index):
    if index==0:
        # Stay on the actual lower pavement and carpet. Do not walk over
        # the raised oval, escalator cases, sofas or four plant stands.
        floor=(box(2,14,33,20)|box(12,21,23,22))-{(4,14),(4,15),(31,14),(31,15)}
        return floor,[(18,22),(18,14),(4,18),(31,18)]
    if index==1:
        # Central route between lockers, podium and benches.
        return box(10,7,16,16),[(13,16),(13,7)]
    if index==2:
        # Only the prepared arena field, not surrounding spectator rings.
        return box(10,8,36,21),[(10,15),(24,15),(36,15)]
    if index==3:
        # One shared lift platform across all three encounters.
        return box(3,6,26,11),[(15,11),(15,6),(8,8),(22,8)]
    if index==4:
        # Upper office platform and center entrance; windows/outside stay solid.
        return box(7,6,26,18)|box(15,19,18,21),[(17,21),(17,10)]
    # Energy Plant ramp and center-right path; seal all dark insets/structures.
    return box(14,18,21,19)|box(15,20,20,22)|box(21,18,24,19)|box(24,12,24,18)|box(14,9,24,11),[(18,22),(18,10)]

def stage(art,seed,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
              not out.resolve().is_relative_to(lab.gon.ROOT),"require fresh hosted scratch")
    _,template,tables=lab.donor_interior(seed)
    out.mkdir()
    witnesses={}
    for slug,(index,meta_sha,png_sha,(w,h)) in PINS.items():
        raw=(art/(slug+".json")).read_bytes()
        png=(art/(slug+".png")).read_bytes()
        lab.need(lab.blob(raw)==meta_sha and lab.blob(png)==png_sha,"approved Wyndon/Plant artwork mismatched")
        meta=json.loads(raw)
        art_=Image.open(io.BytesIO(png)).convert("RGBA")
        lab.need(meta["drawing_only"] is True and meta["tile_grid"]==[w,h] and not meta["playable"] and
                 meta["map_id"] is None and meta["collision"] is None and not meta["events"] and not meta["warps"] and
                 art_.size==(w*32,h*32) and art_.getchannel("A").getextrema()==(255,255),
                 "unexpected production data under a signed image")
        floor,stands=authored(index)
        lab.need(all(0<x<w-1 and 0<y<h-1 for x,y in floor),"a conservative walk mask crosses the board perimeter")
        distance=lab.distances(stands[0],floor)
        lab.need(len(distance)==len(floor) and set(stands)<=set(distance) and len(distance)>20,
                 "detached room has an isolated authored arrival")
        masks=[[15]*w for _ in range(h)]
        for x,y in floor:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
        real=prior.render_layers(art_,floor,set(),w,h)
        body,role,atlas=lab.layer.materialize(real,masks,set(),template,tables,1,"QA_GalarG06_"+slug)
        native=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(native["@data"])
        flags=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not native["@events"] and not native["@encounter_list"] and
                 all(flags[t]&15==masks[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(tiles) if t),
                 "native-format collision/encounters differ from authored sealed room")
        (out/(slug+".rxdata")).write_bytes(body)
        (out/(slug+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(slug+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        witnesses[slug]={"approved_png_git_blob":png_sha,"candidate_map_sha256":sha256(body).hexdigest(),
                         "cells":len(distance),"stands":[[xy,distance[xy]] for xy in stands],
                         "mapid":None,"portals":0,"events":0}
    (out/"receipt.json").write_text(json.dumps({"rooms":witnesses,"installer":False,"native":False,
        "hall_room_added":False,"lift_rooms":1},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G06_APPROVED_WYNDON_TOWER_PLANT_SIX_ROOMS_OK rooms=6 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
