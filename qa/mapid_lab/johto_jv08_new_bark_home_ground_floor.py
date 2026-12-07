"""Zone the actual New Bark player home into food preparation, dining and lounge."""
from copy import deepcopy
from collections import defaultdict
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image

from johto_jv05_violet_gym_approach_floor import ROOT, require, INSIDE_SHA
from johto_jv06_violet_gym_scratch import files,sha
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_native_overlay as overlay
from server.ruby_marshal import loads,text

sys.path.insert(0,str(ROOT/"scripts/regions"))
import build_johto_home1f_v1 as home
from build_johto_violet_stage11 import passage_grid, table_values

W,H,D=16,13,3
N=W*H
WARM,WOOD=1066,1104

# These divisions follow the actual authored furniture, not doors. Use the
# real matching native floors, preserving every visible furniture pixel above.
ZONES = {
    "kitchen": {(x,y):(WOOD if x==6 else WARM) for y in range(2,7) for x in range(1,7)},
    "dining": {(x,y):(WARM if x in (7,11) or y in (2,7) else WOOD)
               for y in range(2,8) for x in range(7,12)},
    "lounge": {(x,y):(WOOD if x in (2,5) or y in (7,10) else WARM)
               for y in range(7,11) for x in range(2,6)},
}


def patch(game,payload,previous,scenario):
    slot=scenario["map_ids"][overlay.HOME]; rel=f"Data/Map{slot:03d}.rxdata"
    orig=loads(payload[rel])
    source_info=loads(overlay.read(game,overlay.INFOS))
    claims=overlay.native_claims(game,source_info)
    require(slot not in claims and previous[rel] is None and not (game/rel).exists() and
            scenario["runtime_ids_only"] is True and 800<=slot<=999 and
            (orig.attrs["@width"],orig.attrs["@height"])==(W,H),
            "not the existing disposable New Bark home")
    palette=loads(payload[overlay.TILES])
    stock=loads(overlay.read(game,overlay.TILES))
    layer=palette[orig.attrs["@tileset_id"]]
    inside=[v for v in stock if v and text(v.attrs["@tileset_name"])=="Inside"]
    require(len(inside)==1 and text(layer.attrs["@tileset_name"])=="Inside","wrong native atlas")
    def sig(p):
        return tuple(zip(*(table_values(p.attrs[k].data,dimension=1)[1] for k in
                           ("@passages","@priorities","@terrain_tags")),strict=True))
    native,projected=sig(inside[0]),sig(layer)
    exact=orig.attrs["@data"].data
    shape,old=table_values(exact,dimension=3)
    same,authored=home.blueprint(tuple(s[0] for s in projected))
    require(shape==(W,H,D) and same==exact,"not the exact authored house floor and furniture")
    furnishings={r["name"]:r for r in authored["furniture"]}
    require({k:(furnishings[k]["x"],furnishings[k]["y"]) for k in
             ("kitchen_counter","dining_table_with_chairs","sofa","stairs_visual")} ==
            {"kitchen_counter":(2,3),"dining_table_with_chairs":(7,4),"sofa":(3,7),"stairs_visual":(12,8)},
            "the authored rooms are no longer aligned to this zoning plan")
    events=orig.attrs["@events"]
    safe_points={(v["x"],v["y"]) for v in authored["proposed_positions"].values()}
    touch={(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    require(safe_points=={(11,9),(11,8),(7,9),(7,8),(6,8)} and len(events)==2 and
            touch=={home.STAIRS_APPROACH,home.DOOR_APPROACH},
            "real return/stairs anchors differ from the source composer")
    entrances=[w for w in scenario["doors"] if w["source"]==slot or w["destination"]==slot]
    require(len(entrances)==4 and all(w["source"]!=w["destination"] for w in entrances),
            "both existing reciprocal home connections are required")
    plan={};zones={}
    for zone,coords in ZONES.items():
        require(not coords.keys() & (safe_points|touch|plan.keys()),"zone overlaps a protected anchor")
        for (x,y),n in coords.items():
            plan[(x,y)]=n
            zones[(x,y)]=zone
    replacement=list(old)
    for (x,y),n in plan.items():
        i=y*W+x
        require(old[i] in (1088,1089) and projected[old[i]]==projected[n]==native[old[i]]==native[n]==(0,0,0),
                "zone collides or changes full native floor behavior")
        replacement[i]=n
    raw=struct.pack("<5I",3,*shape,len(replacement))+struct.pack(f"<{len(replacement)}H",*replacement)
    changed=deepcopy(orig)
    changed.attrs["@data"].data=raw
    pack,_,_,_,write,_=opening.gate.tools(ROOT)
    blob=write(changed,pack)
    actual=loads(blob)
    s,new=table_values(actual.attrs["@data"].data,dimension=3)
    require(s==shape and {i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b}==
            {y*W+x for x,y in plan} and all(v==actual.attrs[k] for k,v in orig.attrs.items() if k!="@data") and
            all(projected[a]==projected[b] for a,b in zip(old,new,strict=True)),
            "candidate touched anything other than the planned floor")
    walk0,reach0=passage_grid(orig,palette);walk1,reach1=passage_grid(actual,palette)
    require(all(walk0(x,y)==walk1(x,y) for x in range(W) for y in range(H)) and
            reach0(safe_points)==reach1(safe_points),"the paths to mother, outside or the stairs changed")
    art_path=game/"Graphics/Tilesets/Inside.png"
    require(sha(art_path.read_bytes())==INSIDE_SHA,"unreviewed native art")
    with Image.open(art_path) as img:
        require(img.size==(256,618*32) and img.format=="PNG","unexpected Inside sheet")
        sheet=img.convert("RGBA")
    # Full composite. A foreground chip is drawn after flooring, so counters,
    # table/chairs, sofa, TV and the rim of the stairs remain visible.
    def render(values):
        canvas=Image.new("RGBA",(W*32,H*32))
        for y in range(H):
            for x in range(W):
                for z in range(D):
                    t=values[x+W*y+z*N]
                    if t:
                        require(t>=384,"unexpected autotile in the true rendered house")
                        row,col=divmod(t-384,8)
                        chip=sheet.crop((col*32,row*32,col*32+32,row*32+32))
                        canvas.alpha_composite(chip,(x*32,y*32))
        return canvas
    b,a=render(old),render(new)
    tiles=defaultdict(set);pixels=defaultdict(int)
    for y in range(b.height):
        for x in range(b.width):
            if b.getpixel((x,y))!=a.getpixel((x,y)):
                pt=(x//32,y//32)
                require(pt in plan,"render altered a pixel outside the zone")
                tiles[zones[pt]].add(pt);pixels[zones[pt]]+=1
    require(tiles.keys()==ZONES.keys() and min(map(len,tiles.values()))>=9 and
            sum(map(len,tiles.values()))>=40 and b.getchannel("A").tobytes()==a.getchannel("A").tobytes(),
            "redesign is not distinct across all three common areas")
    canv=Image.new("RGBA",(b.width*2,b.height));canv.paste(b,(0,0));canv.paste(a,(b.width,0))
    encoded=BytesIO();canv.save(encoded,format="PNG")
    result={"temporary_legacy_qa_slot":slot,"replace_one_overlay_path":rel,"changed_ground_cells":len(plan),
            "render_visible_cells_by_zone":{k:len(v) for k,v in tiles.items()},
            "render_visible_pixels_by_zone":dict(pixels),"walkable_before":reach0(safe_points),
            "walkable_after":reach1(safe_points),"furniture_changed":0,"protected_original_and_planned_anchors":len(safe_points),
            "native_behavior":[0,0,0],"unchanged_existing_room_events":len(events),
            "preserved_reciprocal_door_transfers":len(entrances),"baseline_room_sha256":sha(payload[rel]),
            "candidate_room_sha256":sha(blob),"paired_render_size":list(canv.size),
            "paired_render_sha256":sha(encoded.getvalue()),"external_art_imported":False,
            "game_tested":False,"installed_maps_modified":0}
    return rel,blob,result

def run(sandbox):
    root=sandbox.resolve(strict=True);tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv08-new-bark-home-ground-floor" and
            root.is_relative_to(tmp) and root.name.startswith("blue-johto-native-"),
            "disposable Linux scratch only")
    base=root/"game"
    opening.check_base(base)
    snapshot=files(base)
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,names:geometry.sevenzip_reader(seven,archive,names)
    geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=ROOT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=ROOT,read=read,compact_paths=True)
    require(receipt["can_install"] is False,"expected disposable author preview")
    p,prior,scenario=overlay.build(base,stage,opening.canonical_pbs(root,ROOT,read=read),project=ROOT)
    rel,blob,result=patch(base,p,prior,scenario)
    proposed={**p,rel:blob}
    room_only={n for n in p if p[n]!=proposed[n]}
    require(room_only=={rel},"not the authored player home only")
    target=root/"native-game"
    shutil.copytree(base,target,ignore=shutil.ignore_patterns(".git"))
    overlay.apply_to_copy(base,target,proposed,prior)
    mounted=files(target)
    require(mounted[rel]==sha(blob) and snapshot==files(base) and
            all(mounted[k]==v for k,v in snapshot.items() if k not in proposed) and
            not set(snapshot).intersection(k for k in proposed if overlay.FILE.fullmatch(Path(k).name)),
            "source or stock map mutated")
    print("JOHTO_JV08_NEW_BARK_HOME_ZONING_EXACT_SOURCE_OK "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
