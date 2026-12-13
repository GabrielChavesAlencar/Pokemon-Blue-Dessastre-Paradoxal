"""Program exact White Hill and Route 10 geometry, retaining the signed stair cut.

The demonstrated P+G path includes real grass. No snow is relabelled dry, no
natural encounters or native game actions are enabled, and Wyndon stays sealed.
"""
from collections import deque
import hashlib,io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
import galar_g02_sonia_native_pages as pages
import galar_g02_six_map_bundle as shared

STATION="23-white-hill-station-v1"
ROUTE="10-rota-10-v2"
PIN={
 STATION:("c1d14fc9bb9cff5f97199d52c6e0e244c8f70494","a8020f167e968b3a0ee79f9e2e0c09842adeb99b",25,13,7033,"white_hill_station"),
 ROUTE:("8df953c5d8f0ba9bad4df43131b97b242ef6b432",None,41,84,7020,"route_10")
}
ROUTE_PNG="06ec80f66d224c70c6179927cd6e7d454aa9cfe4bacee0714c7cfb71810e833e"
NORTH=(26,1)
STATION_PLATFORM=(7,79)
ROUTE_CAP=(7,78)
BY_STAIRS={23,24}

def sha(raw):return hashlib.sha256(raw).hexdigest()

def peers(point,cells,stairs):
    x,y=point
    for _,dx,dy,_ in lab.DIRS:
        xy=(x+dx,y+dy)
        if xy not in cells:continue
        if dy and min(y,xy[1])==45 and (not stairs or x not in BY_STAIRS):continue
        yield xy

def dist(source,cells,stairs=True,grass=None):
    q=deque([source]);cost={source:0}
    while q:
        p=q.popleft()
        for target in peers(p,cells,stairs):
            # Optional 0/1 shortest path reports the minimum number of real
            # grass cells. Ordinary distance is unweighted cardinal movement.
            weight=1 if grass is None else int(target in grass)
            value=cost[p]+weight
            if value>=cost.get(target,10**8):continue
            cost[target]=value
            (q.append if weight else q.appendleft)(target)
    return cost

def stage(art,inside,seed,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"require empty hosted scratch")
    reg=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]
    _,template,tables=lab.donor_interior(seed)
    out.mkdir()
    bridges={}
    results={}
    for slug,(meta_pin,png_pin,w,h,mid,role_key) in PIN.items():
        folder=inside if slug==STATION else art
        raw=(folder/(slug+".json")).read_bytes()
        image=(folder/(slug+".png")).read_bytes()
        doc=json.loads(raw)
        png_ok=lab.blob(image)==png_pin if png_pin is not None else sha(image)==ROUTE_PNG
        lab.need(lab.blob(raw)==meta_pin and png_ok,"exact White Hill/R10 approved art changed")
        im=Image.open(io.BytesIO(image)).convert("RGBA")
        record=reg["galar:swsh:"+role_key]
        lab.need((record["owner"],record["state"],record["id"])==("galar","reserved",mid) and
                 im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),
                 "unknown role identity or image dimensions")
        if slug==STATION:
            rows=doc["walk_visual_rows"]
            dry={(x,y) for y in range(1,h-1) for x in range(1,w-1) if rows[y][x]=="."}
            grass=set()
            approach=lab.distances((4,7),dry)
            lab.need(len(dry)==len(approach)==147 and [approach.get(p) for p in ((12,11),(15,6))]==[12,12]
                     and (12,12) not in dry,"White Hill train arrival no longer reaches the signed exit/Mart")
            cap,stand,face,target,target_stand,new_face=(12,12),(12,11),2,7020,STATION_PLATFORM,2
        else:
            rows=doc["geometria"]["visual_mask_rows"]
            dry={(x,y) for y in range(1,h-1) for x in range(1,w-1) if rows[y][x] in "PG"}-{ROUTE_CAP}
            grass={p for p in dry if rows[p[1]][p[0]]=="G"}
            f=dist(STATION_PLATFORM,dry)
            b=dist(NORTH,dry)
            lab.need(len(rows)==h and all(len(row)==w for row in rows) and len(dry)==len(f)==len(b)==535 and
                      len(grass)==172 and f.get(NORTH)==b.get(STATION_PLATFORM)==107 and
                      len(dist(STATION_PLATFORM,dry,False))==255 and len(dist(NORTH,dry,False))==280 and
                      dist(STATION_PLATFORM,dry,True,grass).get(NORTH)==6 and (26,0) not in dry,
                      "missing exact bidirectional stair path, signed grass, or closed Wyndon edge")
            cap,stand,face,target,target_stand,new_face=ROUTE_CAP,STATION_PLATFORM,8,7033,(12,11),8
        masks=[[15]*w for _ in range(h)]
        for x,y in dry:
            active=set(peers((x,y),dry,True)) if slug==ROUTE else {
                (x+dx,y+dy) for _,dx,dy,_ in lab.DIRS if (x+dx,y+dy) in dry}
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
        rendered=visual.render_layers(im,dry-grass,grass,w,h)
        body,role,atlas=lab.layer.materialize(rendered,masks,grass,template,tables,1,"QA_Galar06_"+role_key)
        data=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(data["@data"])
        passage=lab.gon.table_values(role.attrs["@passages"])[1]
        terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not data["@events"] and not data["@encounter_list"] and
            all((passage[t]&15)==masks[(i//w)%h][i%w] and
                (terrain[t]==10)==((i//(w*h)==1) and ((i%w,(i//w)%h) in grass))
                for i,t in enumerate(tiles) if t),"native-format role lost signed traversal or grass")
        shared.check_cell(body,role,cap,stand,face)
        eid=7370 if slug==STATION else 7371
        token="station_to_r10" if slug==STATION else "r10_to_station"
        gate=("defined?(BlueGalarWhiteHillTransit) && BlueGalarWhiteHillTransit.authorize(:%s,self)"%token).encode()
        event=pages.action(eid,*cap,"GALAR_WHITE_HILL_"+token.upper(),[
            pages.cmd(111,0,12,gate),pages.cmd(201,1,0,target,*target_stand,new_face,0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        proposed=pages.mount_only_pages(body,{eid:event})
        (out/(role_key+".rxdata")).write_bytes(proposed)
        (out/(role_key+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(role_key+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        results[role_key]={"reserved_map":mid,"candidate_sha256":sha(proposed),"entry_action":[eid,cap,stand,face],
                           "receiving_map":target,"receiving_stand":target_stand,"walkable":len(dry),
                           "signed_grass_cells":len(grass)}
    (out/"receipt.json").write_text(json.dumps({"roles":results,"native":False,"installed":False,
       "first_train_target":7033,"direct_wyndon_train_before_discovery":False,"wyndon_edge_sealed":True,
       "stair_columns":[23,24],"route10_steps_each_way":107,"minimum_grass_cells":6},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G06_WHITEHILL_R10_REAL_GEOMETRY_OK station=7033 route=7020 steps=107 grass_min=6 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
