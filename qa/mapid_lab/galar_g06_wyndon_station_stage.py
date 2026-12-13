"""Program Wyndon station geometry from two approved rooms, no IDs or train warps."""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
import galar_g06_wyndon_band_stage as city

PINS={
 "concourse":("26-wyndon-estacao-saguao-v1","0a410e9439a4697892242bd715282137c2047e11",
               "beb33c34bd1fd13d320c6b2aadac3658fd32949c",29,19),
 "monorail":("26-wyndon-estacao-monotrilho-v1","beb7700e95e0a1fd8397c62b23e8749a3bc9c13f",
              "7fff51e830b1fe10f8cb98585325136ebc778378",21,14)
}
CONTACTS={
 "concourse":{"street_exit":((14,18),(14,17),2),
              "stairs_up":((14,4),(14,5),8)},
 "monorail":{"stairs_down":((10,13),(10,12),2),
             "rose_line":((10,5),(10,6),8)}
}

def sha(a):return sha256(a).hexdigest()

def stage(faces,inside,seed,prior,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
             and not out.resolve().is_relative_to(lab.gon.ROOT),"scratch only")
    out.mkdir()
    street=out/"street"
    city.stage(faces,seed,street)
    city_body=(street/"wyndon_lower.rxdata").read_bytes()
    city_role=lab.gon.loads((street/"wyndon_lower-role.rxdata").read_bytes())[1]
    previous=json.loads(prior.read_bytes())
    now=json.loads((street/"receipt.json").read_bytes())
    lab.need(now==previous and previous["reserved_main_id"]==7010 and
             previous["station_door_proven"] is False and not lab.gon.loads(city_body).attrs["@events"],
             "earlier exact Wyndon shape or reserved role changed")
    check_cell(city_body,city_role,(26,27),(27,27),4)
    check_cell(city_body,city_role,(27,29),(27,28),2)
    _,template,tables=lab.donor_interior(seed)
    result={}
    for role,(slug,mh,ph,w,h) in PINS.items():
        raw_meta=(inside/(slug+".json")).read_bytes()
        raw_art=(inside/(slug+".png")).read_bytes()
        meta=json.loads(raw_meta)
        im=Image.open(io.BytesIO(raw_art)).convert("RGBA")
        lab.need(lab.blob(raw_meta)==mh and lab.blob(raw_art)==ph and meta["tile_grid"]==[w,h]
            and meta["drawing_only"] is True and meta["map_id"] is None and im.size==(w*32,h*32),
            "not the two signed station-room drawings")
        if role=="concourse":
            floor={(x,y) for x in range(12,17) for y in range(5,18)}
            floor.update((x,y) for x in range(2,27) for y in range(13,18))
            origin,end,want=(14,17),(14,5),12
        else:
            floor={(x,y) for x in range(6,15) for y in range(6,9)}
            floor.update((x,y) for x in range(9,12) for y in range(9,13))
            origin,end,want=(10,12),(10,6),6
        lab.need(lab.distances(origin,floor).get(end)==want,"walk does not reach both threshold stances")
        masks=[[15]*w for _ in range(h)]
        for x,y in floor:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
        layers=visual.render_layers(im,floor,set(),w,h)
        body,ts,atlas=lab.layer.materialize(layers,masks,set(),template,tables,1,"QA_Galar_Wyndon_"+role)
        data=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(data["@data"])
        p=lab.gon.table_values(ts.attrs["@passages"])[1]
        t=lab.gon.table_values(ts.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not data["@events"] and not data["@encounter_list"] and
            all((p[k]&15)==masks[(i//w)%h][i%w] and t[k]!=10 for i,k in enumerate(tiles) if k),
            "output changed sealed room collision or grass")
        for cap,stand,dir in CONTACTS[role].values():
            check_cell(body,ts,cap,stand,dir)
        (out/(role+".rxdata")).write_bytes(body)
        (out/(role+"-role.rxdata")).write_bytes(lab.gon.serialize([None,ts]))
        (out/(role+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        result[role]={"walk_steps":want,"thresholds":CONTACTS[role],"map_sha256":sha(body),
            "approved_graphic_sha256":sha(im.tobytes()),"live_map_id":None}
    proof={"street_lower_body_sha256":sha(city_body),"entry_side_cap_global":[26,57],
           "entry_side_stand_global":[27,57],"entry_side_face":4,"return_face":6,
           "drawn_front_door_open":False,"r10_cap_moved":False,"ordinary_train_untouched":True,
           "rose_line_open":False,"native":False,"installer":False,"station_roles":result}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G06_WYNDON_STATION_SEALED_ROLES_OK rooms=2 side_action=true original_front=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
