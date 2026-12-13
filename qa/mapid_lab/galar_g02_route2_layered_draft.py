"""Independently compose approved Route 2 geometry, donor sprites and native planes.

The flattened approved image is a comparator, never a tile sheet. No events,
connections, encounters, payload upload or production mount.
"""
import io,json
from pathlib import Path
import sys
from PIL import Image,ImageDraw
import numpy as np
import galar_g02_route2_v3_source_diagnostic as pre
import galar_route01_v3_recipe as recipe

W,H=52,42
SIZE=W*16,H*16
NAME="QA_Galar_Route2_7012_Layer"
EDGE_MASKS=pre.core.MASK_STEPS

def coords(points):
    return [(round(x*SIZE[0]/100),round(y*SIZE[1]/100)) for x,y in points]

def painted(mode,default=0):
    z=Image.new(mode,SIZE,default)
    return z,ImageDraw.Draw(z)

def complete_pine_positions(ref):
    first=pre.match_pines(ref)
    rgb=ref[::2,::2]
    witness=rgb[569:615,571:601]
    wanted=np.zeros(witness.shape[:2],dtype=bool)
    for c in pre.TREE_COLORS:
        wanted|=np.all(witness==c,axis=-1)
    pre.need(int(wanted.sum())==1080,"approved silhouette changes")
    strong={(x,y) for x,y,_ in first}
    # Three visible trees whose upper anchor pixel is hidden by neighbors.
    # Match their remaining exact witness pixels independently, with no
    # approved/composited pixel ever used in the native donor art.
    extra=((72,350,984),(668,531,821),(773,36,762))
    for x,y,score in extra:
        compare=rgb[y:y+46,x:x+30]
        pre.need((x,y) not in strong and compare.shape==witness.shape and
            int(np.count_nonzero(np.all(compare[wanted]==witness[wanted],axis=-1)))==score and
            not np.all(compare[1,14]==witness[1,14]),"occluded pine witness or exact placement drifted")
        first.append((x,y,score))
        strong.add((x,y))
    pre.need(len(first)==len(strong)==56,"all 56 approved tree positions must be distinct and accounted")
    return first


def rendered(model,atlas,ref):
    yy,xx=np.mgrid[:SIZE[1],:SIZE[0]]
    rng=np.random.default_rng(7012)
    variation=(np.sin(xx/175+yy/149)*3+np.cos(yy/67)*2+rng.choice([-1,0,1],SIZE[::-1],p=[.02,.96,.02])).astype(np.int16)
    def shade(rgb):
        body=np.zeros((SIZE[1],SIZE[0],4),dtype=np.uint8);body[:,:,:3]=np.clip(
             np.array(rgb,dtype=np.int16)[None,None,:]+variation[:,:,None],0,255)
        body[:,:,3]=255
        return Image.fromarray(body)
    ground=shade((134,159,73));water_mask,wm=painted("L")
    dirt_mask,dm=painted("L");bridge_mask,bm=painted("L")
    grass_mask,gm=painted("L")
    water=shade((68,138,156))
    line=ImageDraw.Draw(water)
    for y in range(12,SIZE[1],18):
        for x in range(10+(y*7)%69,SIZE[0],46+(y%23)):
            line.line((x,y,x+16,y),fill=(80,149,166,255),width=1)
    for part in model["lands"]:
        poly=coords(part["p"]);mode=part["kind"]
        mask,draw=painted("L");draw.polygon(poly,fill=255)
        if mode=="water":
            ground.paste(water,(0,0),mask)
            wm.polygon(poly,fill=255)
            ImageDraw.Draw(ground).line(poly+[poly[0]],fill=(51,124,145),width=2)
            continue
        tone=(183,158,106) if mode=="court" else (145,158,97)
        ground.paste(shade(tone),(0,0),mask)
        wm.polygon(poly,fill=0)
        ImageDraw.Draw(ground).line(poly+[poly[0]],fill=(121,131,71),width=1)
        if mode=="court":dm.polygon(poly,fill=255)
    # Rebuild curved roads as independently authored broad strokes with round joins.
    paths,dr=painted("RGBA")
    for item in model["routes"]:
        points=coords(item["p"]);width=round(SIZE[0]*item["w"]/100*1.75)
        dr.line(points,fill=(202,174,118),width=width,joint="curve")
        dm.line(points,fill=255,width=width,joint="curve")
        radius=width//2
        for x,y in points:
            dr.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(202,174,118))
            dm.ellipse((x-radius,y-radius,x+radius,y+radius),fill=255)
    ground.alpha_composite(paths)
    grass_tile=atlas.crop((224,0,256,32)).resize((16,16),Image.Resampling.NEAREST)
    for entry in model["grass"]:
        gm.polygon(coords(entry["p"]),fill=255)
    vegetation,vg=painted("RGBA")
    for y in range(0,SIZE[1],16):
        for x in range(0,SIZE[0],16):
            vegetation.alpha_composite(grass_tile,(x,y))
    vegetation.putalpha(grass_mask)
    props,draw=painted("RGBA")
    # First water crossing is only the stone bridge, no Surf access.
    draw.rounded_rectangle((313,340,469,402),15,fill="#989384")
    draw.rectangle((340,341,442,408),fill="#696b5e")
    draw.rectangle((341,348,440,395),fill="#9b9788")
    for x in range(342,441,10):
        draw.line((x,348,x,395),fill="#807d70")
    draw.rectangle((340,342,442,346),fill="#c9c0a2")
    draw.rectangle((340,393,442,397),fill="#c9c0a2")
    for x in range(341,442,24):
        for y in (342,393):draw.rectangle((x,y,x+2,y+4),fill="#6c6758")
    bm.rectangle((312,346,456,392),fill=255)
    # Broad staircase and stair inset are attached to the visible court only.
    for x0,y0,x1,y1 in ((716,225,765,274),(700,270,765,334)):
        draw.rectangle((x0,y0,x1,y1),fill="#8d6a46",outline="#806e49",width=2)
        for y in range(y0+4,y1,6):
            draw.line((x0+2,y,x1-2,y),fill="#bb9164",width=2)
    draw.rectangle((755,174,759,263),fill="#896c49")
    for y in range(174,260,7):draw.point((757,y),fill="#c2aa7d")
    house=atlas.crop((0,5344,160,5472)).resize((80,64),Image.Resampling.NEAREST)
    props.alpha_composite(house,(640,121))
    draw.rounded_rectangle((118,594,132,606),4,fill="#4a6370",outline="#e3dea7")
    draw.line((125,606,125,615),fill="#7c775b",width=2)
    draw.polygon(((292,430),(297,422),(300,430),(299,438),(292,438)),fill="#9c9986",outline="#7f8067")

    # Source crop is the authentic donor selected by the Route 1 builder.
    # Placement witnesses are extracted from approved shapes, not used as art.
    pine=atlas.crop(recipe.TREE)
    pine=pine.crop(pine.getbbox()).resize((30,46),Image.Resampling.NEAREST)
    tree_mask, tm=painted("L")
    positions=complete_pine_positions(np.asarray(ref)[:,:,:3])
    for x,y,score in sorted(positions,key=lambda p:[p[1],p[0]]):
        pre.need(0<=x<=SIZE[0]-30 and 0<=y<=SIZE[1]-46 and score>=500,"tree would be cut")
        props.alpha_composite(pine,(x,y))
        tm.rectangle((x+6,y+20,x+24,y+45),fill=255)
    scenes=[i.resize((W*32,H*32),Image.Resampling.NEAREST) for i in (ground,vegetation,props)]
    return scenes,(water_mask,dirt_mask,bridge_mask,grass_mask,tree_mask),positions

def collision(masks):
    water,road,bridge,grass,trees=masks
    can_walk=set();tall=set()
    def px(x,y):return x*16+8,y*16+8
    for y in range(1,H-1):
      for x in range(1,W-1):
        at=px(x,y)
        if trees.getpixel(at):continue
        if bridge.getpixel(at):
            can_walk.add((x,y));continue
        if water.getpixel(at):continue
        if 40<=x<=45 and 7<=y<=11:continue # house footprint and closed arrival cap
        if road.getpixel(at) or grass.getpixel(at):
            can_walk.add((x,y))
        if grass.getpixel(at):tall.add((x,y))
    # The approved south and house contacts are closed Action caps, never seams.
    can_walk.difference_update((pre.ROUTE_CAP,pre.MAG_CAP,*pre.WATER_ONLY))
    d=pre.lab.distances(pre.ROUTE_STAND,can_walk)
    pre.need(pre.MAG_STAND in d and all(p in d for p in pre.BRIDGE_POINTS) and
             all(p not in d for p in (*pre.WATER_ONLY,(15,18),(35,16))),
             "re-authored path did not retain all safe crossing/door witnesses")
    pre.need([d[w] for w in pre.BRIDGE_POINTS]==[30,33,36] and d[pre.MAG_STAND]==62,
             "the three bridge waypoints and intended 62-step approach must match the approval")
    stable=set(d)
    flags=[[15]*W for _ in range(H)]
    for x,y in stable:
        flags[y][x]=sum(bit for bit,dx,dy,_ in EDGE_MASKS if (x+dx,y+dy) not in stable)
    return flags,tall&stable,d

def stage(art,archive,out):
    pre.registry()
    meta,ref=pre.approved(art)
    raw,role,tabs=pre.core.prior.palette_inputs(archive)
    atlas=Image.open(io.BytesIO(raw)).convert("RGBA")
    house,grass=pre.donor_matches(atlas,ref,meta["geometria"]["visual_slot_audit"])
    dry,_,_=pre.dry_art_proof(np.asarray(ref)[:,:,:3],grass)
    pre.need(len(dry)==351 and house["opaque_pixels_exact"]==19448,"original approved witness drift")
    pics,mats,trees=rendered(meta["geometria"]["draft_normalized"],atlas,ref)
    flags,tall,new=collision(mats)
    body,t,p=pre.core.materialize(pics,flags,tall,role,tabs,1,NAME)
    expected=pre.gon.loads(body)
    pre.need(expected.attrs["@events"]=={} and expected.attrs["@encounter_list"]==[],"unexpected activation")
    diff=np.abs(np.asarray(pre.core.assemble(pics),dtype=np.int16)[:,:,:3]-np.asarray(ref,dtype=np.int16)[:,:,:3])
    pre.need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(pre.gon.ROOT),
             "need runner-only scratch")
    out.mkdir()
    (out/"route2-candidate.rxdata").write_bytes(body)
    (out/"route2-role.rxdata").write_bytes(pre.gon.serialize([None,t]))
    (out/"route2-atlas.png").write_bytes(recipe.png(p))
    summary={"schema":"mapid-galar-g02-r02-layered-draft-v1","map_id":7012,
       "map_sha256":pre.sha(body),"source_mask_dry":351,"draft_walkable":len(new),
       "sha256_atlas":pre.sha(recipe.png(p)),"new_bridge_distances":[new[x] for x in pre.BRIDGE_POINTS],
       "new_stand_distance":new[pre.MAG_STAND],"draft_grass_cells":len(tall),"trees_placed":len(trees),
       "source_trees_declared":56,"occluded_anchor_witnesses":3,"mean_rgb_error":round(float(diff.mean()),4),
       "approved_art_sha256":pre.IMAGE_SHA,"native_game":False,"art_ready":False,
       "active_warps":0,"encounters":0,"installer":False}
    (out/"receipt.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(f"MAPID_GALAR_G02_R02_LAYERED_DRAFT_OK connected={len(new)} steps={new[pre.MAG_STAND]} "
          f"grass={len(tall)} trees=56/56 native=false mounted=false")

if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("usage: route2-layers APPROVED_ART DONOR QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
