"""Compile approved BW1 layouts into private, disconnected RGSS QA overlays."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from mount_unova_r01_v5 import GAME_CLASSES, ROOT, need, table, transfers
from author_sinnoh_playable_j10 import build_rxdata
from mount_nuvema_interiors_static import route
from mount_unova_accumula_raster_static import stage_script
from server.ruby_marshal import loads
from stage import serialize
from unova_r02_v2_visual_preflight import inside

CASES = {
    "striaton": (4066, "unova:bw:striaton_city", "striaton-v1", (77,28)),
    "skyarrow": (4065, "unova:bw:skyarrow_bridge", "skyarrow-v1", (43,79)),
    "r05": (4050, "unova:bw:route_05", "r05-v1", (68,34)),
    "striaton-gym": (4067, "unova:bw:striaton_gym", "striaton-gym-v1", (18,32)),
}

def read_json(path):
    return json.loads(path.read_bytes())

def points(w, h, test):
    return {(x,y) for y in range(h) for x in range(w) if test(x+.5,y+.5)}

def box(x,y,b):
    return b[0] <= x <= b[2] and b[1] <= y <= b[3]

def layout(case, g, w, h):
    if case == "striaton":
        p=g["geometry"]
        scale=p["uniform_transform"]
        def plaza(x,y):
            gx,gy=x*32/scale,y*32/scale
            if not (0 < x < w-1 and 0 < y < h-1):
                return False
            if not inside(gx,gy,p["dry_walks"]["main_city"]):
                return False
            if any(inside(gx,gy,a) for a in p["water"].values()):
                return False
            return not any(box(x*32,y*32,(*a["native_pos"],
                a["native_pos"][0]+a["native_dimensions"][0],
                a["native_pos"][1]+a["native_dimensions"][1])) for a in p["building_facades"].values())
        walk=points(w,h,plaza)
        spawn=(47,12)
        reach=route(walk,spawn)
        need({(42,11),(54,12),(53,18)} <= reach, "Striaton plaza approaches disconnected")
        need(not any(y in (0,h-1) or x in (0,w-1) for x,y in walk),"Striaton boundary opened")
        return walk,spawn,{"confirmed_walkable_component":len(reach),"scope":"urban plaza; garden and bridges not connected",
            "route2_open":False,"route3_open":False,"dreamyard_open":False,"gym_door_open":False}
    if case == "skyarrow":
        p=g["geometry"]
        sx,sy=p["guide_to_preview_xy"]
        left,top,_,_=p["guide_crop"]
        width=p["pedestrian_width_guide_px"]
        gx,first=p["pedestrian_deck_center_north"][0]
        _,end=p["pedestrian_deck_center_north"][1]
        def straight(x,y):
            px,py=left+x*32/sx,top+y*32/sy
            return abs(px-gx)<width/2 and first<=py<=end
        walk=points(w,h,straight)
        spawn=(18,64)
        reach=route(walk,spawn)
        need((18,2) in reach and reach==walk,"Skyarrow straight pedestrian deck disconnected")
        need(all(0<y<h-1 and 0<x<w-1 for x,y in walk),"Skyarrow outer boundary opened")
        return walk,spawn,{"confirmed_walkable_component":len(reach),
            "scope":"straight pedestrian deck; spiral apron transition not activated",
            "lower_vehicle_road_open":False,"pinwheel_open":False,"castelia_open":False}

    if case == "r05":
        s=g["shape"]
        forbidden=lambda x,y: (inside(x,y,s["water"]) or
            any(inside(x,y,q) for q in s["cliffs"]) or
            box(x,y,s["trailer_shape_bounds"]) or
            any(abs(x-a)<.5 and min(b,d)<=y<=max(b,d) if a==c else
                abs(y-(b+(x-a)*(d-b)/(c-a)))<.5 and min(a,c)<=x<=max(a,c)
                for fence in s["fences"] for (a,b),(c,d) in zip(fence,fence[1:])))
        walk=points(w,h,lambda x,y: not forbidden(x,y) and (
            inside(x,y,s["road"]) or box(x,y,s["east_apron"]) or box(x,y,s["west_apron"])))
        spawn, far=(9,15),(62,20)
        blocked={(7,15),(8,15),(63,20)}
        walk-=blocked
        reach=route(walk,spawn)
        need(far in reach and blocked.isdisjoint(walk),"Route 5 apron connection or gate failed")
        need(all(0<x<w-1 and 0<y<h-1 for x,y in walk),"Unexpected Route 5 open boundary")
        return walk,spawn,{"far_apron":far,"sealed":sorted(blocked),"west_bridge_open":False,
            "confirmed_walkable_component":len(reach),
            "story_events_pending_rebinding":["Cheren","Alder","preschoolers","drawbridge lowering"]}
    g=g["geometry_px_top_left"]
    # Sample the interior only. Keep all three curtains fully shut; no answers,
    # moves or leader gates are emulated by the bitmap or by a touch transfer.
    curtains={(x,y) for y in range(h) for x in range(w)
              if any(top <= (y+.5)*32 <= bot for _,top,_,bot,_ in g["curtains_south_to_north"])}
    walk=points(w,h,lambda x,y: 5<=x<=13 and 4<=y<=31) - curtains
    spawn=(8,30)
    reach=route(walk,spawn)
    need((8,26) in reach and (8,20) not in reach and (8,5) not in reach,
         "Gym entrance disconnected or a curtain permits bypass")
    need(curtains.isdisjoint(walk) and all((x,h-1) not in walk for x in range(w)),
         "Gym curtain or exterior door unexpectedly opened")
    return walk,spawn,{"closed_curtains":3,"answers_south_to_north":g["answers_south_to_north"],
        "confirmed_walkable_component":len(reach),"story_events_pending_rebinding":["type panels","leaders","badge"]}

def build(case,stock,work,archive,*,spec=None,layout_adapter=None,late_source=False):
    mid,owner,slug,grid=spec or CASES[case]
    records=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    keys={k:v["id"] for k,v in records.items() if v["owner"]=="unova" and v["state"]=="reserved"}
    need(len(keys)==len(set(keys.values())), "Duplicate MapID in central registry")
    need(keys.get(owner)==mid, "Wrong Unova owner")
    if late_source:
        expected = {
            "unova-mistralton-gym-skyla": (
                4033, "unova:bw:mistralton_gym", "un06_skyla_kanto_landings_layout.py",
                ('"unova:bw:mistralton_gym"', '(4033,"unova","reserved")')),
            "unova-icirrus-gym-brycen": (
                4025, "unova:bw:icirrus_gym", "un06_brycen_ice_layout.py",
                ('"unova:bw:icirrus_gym"', '("unova",4025,"reserved")')),
            "unova-opelucid-gym-iris": (
                4042, "unova:bw:opelucid_gym", "un07_opelucid_neutral_layout.py",
                ('("opelucid_gym",4042)', '"map_reference":4042')),
        }
        expected_id, expected_owner, source, witnesses = expected[slug]
        need((mid,owner)==(expected_id,expected_owner),"The late drawing was not mapped to its existing gym")
        witness = (Path(__file__).parent/source).read_text()
        need(all(s in witness for s in witnesses),"Legacy gym identity evidence changed")
        draft,=[m for m in read_json(archive/"index.json")["maps"] if m["slug"]==slug]
        need(draft["visual_status"]=="approved" and draft["mapid"] is None,
             "Expected approved visual record whose MapID was not assigned")
        png=draft["png"]
        geom=draft["geometry"]
        entry={"title":draft["title"],"art":[{"file":png["file"],"sha256":png["sha256"],
                      "dimensions_px":[png["width_px"],png["height_px"]]}],
               "geometry":{"staged_file":geom["file"],"sha256":geom["sha256"]}}
    else:
        entry,=[m for m in read_json(archive/"manifest.json")["maps"] if m["slug"]==slug]
    original=entry["geometry"].get("staged_file")
    evidence_root=archive if original else ROOT
    rel=original or entry["github_approval_geometry"]["geometry_path"]
    gpath=(evidence_root/rel).resolve()
    need(gpath.is_relative_to(evidence_root.resolve()),"Approved geometry escaped its evidence root")
    gbytes=gpath.read_bytes()
    need(sha256(gbytes).hexdigest()==entry["geometry"]["sha256"],"Approved geometry digest changed")
    g=json.loads(gbytes)
    if late_source:
        need(g["schema"]=="unova-visual-geometry-v1" and g["slug"]==slug and
             g["map_id"] is None and g["art_sha256"]==entry["art"][0]["sha256"] and
             tuple(g["visual_geometry"]["grid"])==grid,
             "Visual evidence identity changed")
    elif spec is not None:
        claimed={g[k] for k in ("id","map_id","mapid") if k in g}
        history_owner_fields = {
            "castelia-v1": ("castelia_city", "registry"),
            "nimbasa-v1": ("nimbasa_city", "registry_blob"),
            "driftveil-city-v1": ("reserved_city", "registry_blob"),
            "driftveil-drawbridge-v1": ("reserved_drawbridge", "registry_blob"),
            "desert-resort-v1": ("mapid_desert", "registry_blob"),
        }
        if not claimed and slug in history_owner_fields:
            field, provenance = history_owner_fields[slug]
            history = g["history"]
            need(history[field] == mid and history[provenance] ==
                 "0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11",
                 "Pinned historical record did not identify the approved location")
            claimed = {mid}
        registry_forms = {
            "dreamyard-exterior-v1": (("registry",), "map_id"),
            "lostlorn-forest-v1": (("registry","location"), "id"),
            "undella-town-v1": (("registry",), "map"),
            "tubeline-bridge-v1": (("regional_record",), "id"),
        }
        if not claimed and slug in registry_forms:
            path, id_field = registry_forms[slug]
            reg = g
            for field in path:
                reg = reg[field]
            need(reg["key"] == owner and reg[id_field] == mid and reg["state"] == "reserved",
                 "Approved specific registry fields did not prove ownership")
            claimed = {mid,owner}
        projection_records={
            "icirrus-moor-v2": ("registry","moor_id","moor_key"),
            "marvelous-bridge-v1": ("contract","id","key"),
            "anville-town-v1": ("registration","mapid","key"),
            "giant-chasm-exterior-v1": ("registry",None,"key"),
        }
        if not claimed and slug in projection_records:
            record_name,id_field,key_field=projection_records[slug]
            record=g[record_name]
            recorded_id=record[id_field] if id_field else g["reserved_mapid"]
            need(recorded_id==mid and record[key_field]==owner,
                 "Exact projected MapID record did not identify the approved location")
            claimed={mid,owner}
        if not claimed and isinstance(g.get("registry"),dict):
            reg=g["registry"]
            need(reg.get("key",reg.get("symbol"))==owner and reg.get("id")==mid,
                 "Registry-scripted evidence did not bind the expected owner")
            claimed={mid,owner}
        need(bool(claimed) and claimed<={mid,owner},"Wrong or contradictory authored geometry owner")
    elif case == "skyarrow":
        need(g["registry"]["symbol"]==owner and g["registry"]["id"]==mid,"Wrong bridge geometry owner")
    elif case == "striaton":
        need(g["id"]==owner and g["history"]["mapid"]==mid,"Wrong city geometry owner")
    else:
        need(g.get("id",g.get("mapid"))==mid,"Geometry assigned to wrong MapID")
    art,=entry["art"]
    art_path=(archive/art["file"]).resolve()
    need(art_path.is_relative_to(archive.resolve()),"Artwork escaped approved archive")
    raw=art_path.read_bytes()
    need(sha256(raw).hexdigest()==art["sha256"],"Approved artwork digest changed")
    image=Image.open(BytesIO(raw)).convert("RGBA")
    w,h=grid
    need(image.size==(w*32,h*32) and list(image.size)==art["dimensions_px"],"Approved grid changed")
    walk,spawn,detail=(layout_adapter or layout)(case,g,w,h)
    return mount_image(mid, entry["title"], image, walk, spawn, detail, stock, work,
                       art["sha256"])

def mount_image(mid,title,image,walk,spawn,detail,stock,work,approved_digest):
    w,h = image.width//32, image.height//32
    grid = (w,h)
    need(image.size==(w*32,h*32) and spawn in walk,"Wrong QA canvas or unsafe spawn")
    need(all(0<x<w-1 and 0<y<h-1 for x,y in walk),"QA canvas border opened")
    data=stock/"Data"
    orig_tiles=loads((data/"Tilesets.rxdata").read_bytes())
    orig_infos=loads((data/"MapInfos.rxdata").read_bytes())
    need(mid not in orig_infos and 4040 not in orig_infos and not (data/f"Map{mid}.rxdata").exists(),
         "Cannot replace a stock map or let Castle enter scope")
    tiles=deepcopy(orig_tiles); infos=deepcopy(orig_infos)
    slot=len(tiles); label=f"UnovaApprovedGeometry{mid}"
    t=deepcopy(tiles[1])
    t.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
        "@autotile_names":[b""]*7, "@panorama_name":b"", "@fog_name":b"", "@battleback_name":b"",
        "@passages":table((386,1,1),[15]*385+[0]),
        "@priorities":table((386,1,1),[0]*386),"@terrain_tags":table((386,1,1),[0]*386)})
    tiles.append(t)
    info=deepcopy(next(iter(infos.values())))
    info.attrs.update({"@name":(title+" [QA]").encode(),"@parent_id":0,
                       "@order":max(o.attrs["@order"] for o in infos.values())+1,
                       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos[mid]=info
    layers=[[385 if (x,y) in walk else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    m=loads(build_rxdata({"width":w,"height":h,"tileset_id":slot,"layers":layers},b""))
    from compile_sinnoh_playable_j04 import passable_point
    def is_open(x,y):
        try:
            return passable_point(m,tiles,x,y)
        except ValueError as exc:
            if str(exc) != "SINNOH_J04_BLOCKED:EVENT_TILE_BLOCKED":
                raise
            return False
    need(set() == set(m.attrs["@events"]) and not transfers(m) and
         all(is_open(x,y)==((x,y) in walk) for x in range(w) for y in range(h)),
         "Collision readback, intended seals or event isolation failed")
    out=work/"overlay"
    (out/"Data").mkdir(parents=True)
    folder=out/"Graphics/Pictures"/f"UnovaGeometry{mid}QA"
    folder.mkdir(parents=True)
    (out/"Graphics/Tilesets").mkdir()
    Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/(label+".png"))
    for name,obj,classes in ((f"Map{mid}.rxdata",m,GAME_CLASSES),("MapInfos.rxdata",infos,()),
                             ("Tilesets.rxdata",tiles,())):
        content=serialize(obj,classes) if classes else serialize(obj)
        need(loads(content)==obj,"RGSS serialization readback failed: "+name)
        (out/"Data"/name).write_bytes(content)
    need(tiles[:-1]==orig_tiles and {k:v for k,v in infos.items() if k!=mid}==orig_infos,
        "Changed unrelated shared entries")
    pages=[]
    replay=Image.new("RGBA",image.size)
    for y in range(0,image.height,512):
        for x in range(0,image.width,512):
            bounds=(x,y,min(x+512,image.width),min(y+512,image.height))
            p=folder/f"{len(pages):03d}.png"
            image.crop(bounds).save(p)
            with Image.open(p) as cut:
                replay.paste(cut,(x,y))
            pages.append({"bounds":bounds,"sha256":sha256(p.read_bytes()).hexdigest()})
    need(replay.tobytes()==image.tobytes(),"Paged artwork changed")
    code=(Path(__file__).parent/"mount_unova_accumula_raster_static.rb").read_text()
    nx,ny=(image.width+511)//512,(image.height+511)//512
    code=(code.replace("UnovaApprovedAccumulaRasterQA",f"UnovaGeometry{mid}RasterQA")
        .replace("4005",str(mid)).replace(f"UnovaApprovedTown{mid}",label)
        .replace("UnovaAccumulaQA",f"UnovaGeometry{mid}QA")
        .replace("(0...3).flat_map { |iy| (0...3)",f"(0...{ny}).flat_map {{ |iy| (0...{nx})")
        .replace("1152-x",f"{image.width}-x").replace("1088-y",f"{image.height}-y")
        .replace("Accumula QA",f"Unova {mid} QA"))
    stage_script(data/"Scripts.rxdata",out/"Data/Scripts.rxdata",code.encode())
    (work/"raster.rb").write_text(code)
    receipt={"mapid":mid,"mount_geometry_only":True,"approved_sha256":approved_digest,
        "spawn":spawn,"grid":grid,"open_cells":len(walk),"pages":pages,
        "external_transfers":0,"events_mounted":0,"engine_test":False,"campaign_changed":False,**detail}
    (work/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_INDEPENDENT_GEOMETRY_MOUNT_STATIC_OK",mid,len(walk),len(pages))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=CASES,required=True)
    for n in ("stock","work","archive"):
        p.add_argument("--"+n, type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive)
