"""Distinct Sprout Tower 1F approach and upper landing, in the real authored QA composer."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image

from johto_jv05_violet_gym_approach_floor import ROOT, require, table_values, INSIDE_SHA
from johto_jv06_violet_gym_scratch import files,sha
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_sprout_entry as sprout
from server.ruby_marshal import loads,text

W,H,D=20,16,3
N=W*H
FRAME, AISLE=1066,1104

# Read as a continuous turn from the door at (9,12), past the chamber to
# the east landing. These are existing native floor materials, not new tiles.
DESIGN = {
    4:  "       ....F  ",
    5:  "   ....F..F   ",
    6:  "   F..F...F   ",
    7:  "  F...F...F   ",
    8:  "  F...FFFFF   ",
    9:  "  F...F       ",
    10: "  F...F       ",
    11: "  F...F       ",
}
X0=5
PLANNED = {(X0+i,y):(FRAME if t=="F" else AISLE)
           for y,line in DESIGN.items() for i,t in enumerate(line) if t in ".F"}


def patch(game,payload,previous,scenario):
    spec_path=ROOT/"data/regions/johto-stage11-violet.json"
    spec_bytes=spec_path.read_bytes()
    spec=json.loads(spec_bytes)
    builder,passage,unpack=sprout.room_blueprint(ROOT)
    protected={sprout.ENTRY,sprout.WAYPOINT,sprout.EXIT}
    protected.update((w["x"],w["y"]) for w in spec["warps"] if w["source"]==sprout.SYMBOL)
    protected.update(tuple(w["arrival"]) for w in spec["warps"] if w["target"]==sprout.SYMBOL)
    protected.update((n["x"],n["y"]) for n in spec["npcs"] if n["source"]==sprout.SYMBOL)
    require(protected=={(9,12),(9,6),(9,13),(14,5),(14,6),(7,7)},
            "reviewed exits, landing or Sage anchors drifted")
    plan={xy:t for xy,t in PLANNED.items() if xy not in protected}
    require(len(plan)>=38 and {5,11}<=set(y for _,y in plan),
            "passage is incomplete")
    tower=scenario["sprout"]
    slot=tower["inside"][0]; rel=f"Data/Map{slot:03d}.rxdata"
    orig=loads(payload[rel])
    source_info=loads(overlay.read(game,overlay.INFOS))
    claims=overlay.native_claims(game,source_info)
    require(slot not in claims and previous[rel] is None and not (game/rel).exists() and
            scenario["runtime_ids_only"] is True and 800<=slot<=999 and
            text(loads(payload[overlay.INFOS])[slot].attrs["@name"])=="Sprout Tower 1F - QA",
            "not the preexisting composer-assigned ephemeral Tower slot")
    require(tower["inside"][1:]==list(sprout.WAYPOINT) and len(tower["doors"])==2 and
            {int(r["source"]) for r in tower["doors"]}=={slot,tower["outside"][0]},
            "disposable Tower's reciprocal exits changed")
    palette=loads(payload[overlay.TILES])
    stock=loads(overlay.read(game,overlay.TILES))
    layer=palette[orig.attrs["@tileset_id"]]
    inside=[v for v in stock if v and text(v.attrs["@tileset_name"])=="Inside"]
    require(len(inside)==1 and text(layer.attrs["@tileset_name"])=="Inside","wrong native atlas")
    signatures=tuple(zip(*(unpack(layer.attrs[k].data,dimension=1)[1] for k in
                           ("@passages","@priorities","@terrain_tags")),strict=True))
    native=tuple(zip(*(unpack(inside[0].attrs[k].data,dimension=1)[1] for k in
                       ("@passages","@priorities","@terrain_tags")),strict=True))
    exact=orig.attrs["@data"].data
    shape,old=unpack(exact,dimension=3)
    require(shape==(W,H,D) and builder("tower",tuple(s[0] for s in signatures),W,H)==exact,
            "not the real Stage11 Sprout Tower floor produced on this run")
    events=orig.attrs["@events"]
    require(len(events)==1 and {(e.attrs["@x"],e.attrs["@y"],text(e.attrs["@name"])) for e in events.values()}==
            {(*sprout.EXIT,"JH_SPROUT_1F_RETURN_VIOLET_QA")},"existing local exit differs")
    replacement=list(old)
    for (x,y),t in plan.items():
        q=y*W+x
        require(old[q] in (1088,1089) and old[q+N]==old[q+2*N]==0 and
                native[old[q]]==native[t]==signatures[old[q]]==signatures[t]==(0,0,0),
                "layout covered furnishing or changed floor behavior")
        replacement[q]=t
    raw=struct.pack("<5I",3,*shape,len(replacement))+struct.pack(f"<{len(replacement)}H",*replacement)
    out=deepcopy(orig)
    out.attrs["@data"].data=raw
    pack,_,_,_,write,_=opening.gate.tools(ROOT)
    blob=write(out,pack)
    actual=loads(blob)
    s,new=unpack(actual.attrs["@data"].data,dimension=3)
    require(s==shape and {i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b}==
            {y*W+x for x,y in plan} and all(v==actual.attrs[k] for k,v in orig.attrs.items() if k!="@data"),
            "changed a protected event, layer, or attribute")
    walk0,reach0=passage(orig,palette);walk1,reach1=passage(actual,palette)
    gates=(sprout.ENTRY,sprout.WAYPOINT,sprout.EXIT,(14,5),(14,6),(7,7))
    require(all(walk0(x,y)==walk1(x,y) for x in range(W) for y in range(H)) and
            reach0(gates)==reach1(gates)==tower["static_reachable_tiles"] and
            all(signatures[a]==signatures[b] for a,b in zip(old,new,strict=True)),
            "one of the existing or planned traversal gates changed")
    art_path=game/sprout.INSIDE_GRAPHIC
    require(sha(art_path.read_bytes())==INSIDE_SHA,"unreviewed native art")
    with Image.open(art_path) as img:
        require(img.size==(256,618*32) and img.format=="PNG","unexpected Inside sheet")
        sheet=img.convert("RGBA")
    # 13x11 crop, with sources and room location unchanged; never export art.
    def render(values):
        canvas=Image.new("RGBA",(13*32,11*32))
        for y in range(3,14):
            for x in range(5,18):
                for z in range(3):
                    t=values[x+W*y+z*N]
                    if t:
                        require(t>=384,"render area uses an unreviewed autotile")
                        row,col=divmod(t-384,8)
                        chip=sheet.crop((col*32,row*32,col*32+32,row*32+32))
                        canvas.alpha_composite(chip,((x-5)*32,(y-3)*32))
        return canvas
    b,a=render(old),render(new)
    diffs={}
    for y in range(b.height):
        for x in range(b.width):
            if b.getpixel((x,y))!=a.getpixel((x,y)):
                pt=(x//32+5,y//32+3)
                diffs[pt]=diffs.get(pt,0)+1
    require(diffs.keys()==plan.keys() and min(diffs.values())>=96 and
            b.getchannel("A").tobytes()==a.getchannel("A").tobytes() and spec_path.read_bytes()==spec_bytes,
            "render did not show the full passage or modified its protected specification")
    canv=Image.new("RGBA",(b.width*2,b.height));canv.paste(b,(0,0));canv.paste(a,(b.width,0))
    encoded=BytesIO();canv.save(encoded,format="PNG")
    result={"temporary_legacy_qa_slot":slot,"replace_one_overlay_path":rel,
            "changed_ground_cells":len(diffs),"changed_pixels":sum(diffs.values()),
            "visual_style":"turning approach and separate framed upper landing",
            "walkable_before":reach0(gates),"walkable_after":reach1(gates),
            "protected_original_and_planned_anchors":len(protected),"native_behavior":[0,0,0],
            "unchanged_existing_room_events":1,"preserved_reciprocal_door_transfers":2,
            "baseline_room_sha256":sha(payload[rel]),"candidate_room_sha256":sha(blob),
            "paired_render_size":list(canv.size),"paired_render_sha256":sha(encoded.getvalue()),
            "external_art_imported":False,"game_tested":False,"installed_maps_modified":0}
    return rel,blob,result


def run(sandbox):
    root=sandbox.resolve(strict=True);tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv07-sprout-tower-passage" and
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
    require(room_only=={rel},"not the authored tower only")
    target=root/"native-game"
    shutil.copytree(base,target,ignore=shutil.ignore_patterns(".git"))
    overlay.apply_to_copy(base,target,proposed,prior)
    mounted=files(target)
    require(mounted[rel]==sha(blob) and snapshot==files(base) and
            all(mounted[k]==v for k,v in snapshot.items() if k not in proposed) and
            not set(snapshot).intersection(k for k in proposed if overlay.FILE.fullmatch(Path(k).name)),
            "source or stock map mutated")
    print("JOHTO_JV07_SPROUT_TOWER_1F_PASSAGE_EXACT_SOURCE_OK "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
