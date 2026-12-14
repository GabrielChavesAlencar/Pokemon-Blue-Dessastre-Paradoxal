"""Mount Nacrene Museum's approved pre-theft geometry in a bounded static QA pair."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output

from mount_nuvema_interiors_static import create_layers, route as reachable
from mount_unova_r01_v5 import ROOT, GAME_CLASSES, need, table, transfers
from mount_unova_wellspring_static import DONOR, add_warp
from author_sinnoh_playable_j10 import build_rxdata
from build_johto_events import ruby
from compile_sinnoh_playable_j04 import passable_point
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from server.ruby_marshal import loads
from stage import serialize
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases
from un03_kanto_palette_inventory import PREFIX
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_kanto_outside import E, MUSEUM_FRONT, draw as draw_city, probe as prove_city
from un04_route3_kanto_source import data_patch
from unova_r02_v2_visual_preflight import inside

CITY,MUSEUM,LIBRARY=4035,4037,4036
DIMS=(18,21)
DOOR,ARRIVAL,CITY_LANDING=(8,20),(8,19),(20,9)
ART="interiors-initial-27/nacrene-museum-v1/Unova-Museu-Nacrene-V1-mapa-32px.png"
PIN="14a7512e2c8a42035d493ccb9f2e85894e8890bcb17e42048a2dbf8df9122c15"

def footprint(g):
    def inbox(point, box):
        x,y=point
        l,t,r,b=box
        return l<=x<r and t<=y<b
    need(g["id"]==MUSEUM and g["art"]["grid"]==list(DIMS) and
         g["art"]["map_with_skull_sha256"]==PIN,"Wrong approved museum geometry")
    d=g["geometry"]
    positive=[d["blue_hall_outline_px"],d["brown_rear_landing_outline_px"]]
    block=[d["fossil_west_bbox_px"],d["artifacts_east_bbox_px"],
           d["meteorite_northwest_bbox_px"],d["northern_gym_threshold_visual_only_px"],
           (192,209,384,401)]
    allowed={DOOR}
    for y in range(1,20):
        for x in range(1,17):
            point=(32*x+16,32*y+16)
            if (any(inside(*point,b) for b in positive) or inbox(point,d["central_stair_bbox_px"])) and not any(inbox(point,b) for b in block):
                allowed.add((x,y))
    reached=reachable(allowed,ARRIVAL)
    need({DOOR,(5,10),(12,10),(8,5),(8,3)}<=reached and (8,1) not in reached,
         "Closed library threshold or museum hall route regressed")
    return reached

def compile_pair(stock, work, archive, frlg):
    need(check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==DONOR,
         "Wrong disposable QA revision")
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,i in (("nacrene_city",CITY),("nacrene_museum",MUSEUM),("nacrene_gym",LIBRARY)):
        row=reg[f"unova:bw:{key}"]
        need(row["id"]==i and row["owner"]=="unova" and row["state"]=="reserved","MapID ownership drift")
    g=json.loads((ROOT/"qa/mapid_lab/unova-nacrene-museum-v1-geometry.json").read_bytes())
    reached=footprint(g)
    raw=(archive/ART).read_bytes()
    need(sha256(raw).hexdigest()==PIN,"Museum PNG is not the approved intact-skull state")
    layer,flags,museum_png=create_layers(raw,reached,*DIMS)
    city_report=prove_city(frlg)
    need(city_report["events_installed"]==0,"Pre-existing Nacrene scene would be lost")
    evidence,out_pal=source_cases(frlg)
    choice=evidence["tiles"]
    tokens={0:0,GRASS:choice["grass"]["tile"],PATH:choice["path"]["tile"],WATER:choice["water_barrier"]["tile"],
            TREE:choice["tree_barrier"]["tile"],FENCE:choice["fence_barrier"]["tile"],ROCK:choice["rock_barrier"]["tile"],
            LAMP:choice["trim_passable"]["tile"],FLOWERS:choice["flower_passable"]["tile"]}
    s=draw_city()
    w,h=s["width"],s["height"]
    city=loads(build_rxdata({**s,"tileset_id":1,"layers":[
        *[[tokens[t] for t in row] for row in s["layers"][:2]],[0]*(w*h)]},b""))
    data_patch(city,E,tokens[PATH],tokens[TREE],width=w,height=h)
    need(not borders(city,[None,out_pal]),"Historical city enabled an unrelated exit")
    museum=loads(build_rxdata({"symbol":"Unova QA museum","width":18,"height":21,"tileset_id":1,
                              "layers":[layer,[0]*378,[0]*378]},b""))
    infos=loads((stock/"Data/MapInfos.rxdata").read_bytes())
    tiles=loads((stock/"Data/Tilesets.rxdata").read_bytes())
    original_infos,original_tiles=deepcopy(infos),deepcopy(tiles)
    need(len(infos)==207 and not ({CITY,MUSEUM,LIBRARY,4040}&infos.keys()) and
         not any((stock/f"Data/Map{i}.rxdata").exists() for i in (CITY,MUSEUM,LIBRARY)),
         "Temporary map IDs already occupied")
    out_png=check_output(["7z","x","-so",str(frlg),PREFIX+"Graphics/Tilesets/Outside.png"],timeout=30)
    need(sha256(out_png).hexdigest()==OUTSIDE_SHA,"Wrong historical exterior PNG")
    delta={}
    for i,m,name,png in ((CITY,city,"UnovaNacreneCityHistoricalQA",out_png),
                         (MUSEUM,museum,"UnovaNacreneMuseumApproved4037",museum_png)):
        slot=len(tiles)
        pal=deepcopy(out_pal)
        pal.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
                          "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        if i==MUSEUM:
            n=len(flags)
            pal.attrs.update({"@passages":table((n,1,1),flags),"@priorities":table((n,1,1),[0]*n),
                              "@terrain_tags":table((n,1,1),[0]*n)})
        tiles.append(pal)
        m.attrs["@tileset_id"]=slot
        infos[i]=ruby("RPG::MapInfo",name=f"[Unova QA] {i}".encode(),parent_id=0,
                      order=max(v.attrs["@order"] for v in infos.values())+1,
                      expanded=False,scroll_x=0,scroll_y=0)
        delta[f"Graphics/Tilesets/{name}.png"]=png
    add_warp(city,MUSEUM_FRONT,MUSEUM,ARRIVAL,8)
    add_warp(museum,DOOR,CITY,CITY_LANDING,2)
    for i,m,pts,target in ((CITY,city,(MUSEUM_FRONT,CITY_LANDING),MUSEUM),
                           (MUSEUM,museum,(DOOR,ARRIVAL),CITY)):
        need(all(passable_point(m,tiles,*xy) for xy in pts),"Museum seam landing blocked")
        all_transfers=transfers(m)
        need(len(all_transfers)==1 and all_transfers[0][1][1]==target,"Unexpected museum access")
        data=serialize(m,GAME_CLASSES)
        need(loads(data)==m,"Museum map serialization did not round trip")
        delta[f"Data/Map{i}.rxdata"]=data
    need(tiles[:len(original_tiles)]==original_tiles and
         all(infos[x]==v for x,v in original_infos.items()),"Retained stock records drifted")
    delta.update({"Data/MapInfos.rxdata":serialize(infos),"Data/Tilesets.rxdata":serialize(tiles)})
    work.mkdir(exist_ok=False)
    for file,payload in delta.items():
        dest=work/"isolated-overlay"/file
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(payload)
    receipt={"approved_map":MUSEUM,"historical_neighbor":CITY,"verified_passages":2,
             "dry_museum_cells":len(reached),"art_state":"before_skull_theft",
             "library_gate_closed":True,"story_in_fixture":False,"engine_tested":False,
             "campaign_changed":False,"new_mapid":False}
    (work/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_APPROVED_NACRENE_MUSEUM_STATIC_OK",json.dumps(receipt))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","work","archive","frlg"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    compile_pair(a.stock,a.work,a.archive,a.frlg)
