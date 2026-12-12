"""Detached Galar Map7022, re-authored from approved 50x72 V2 design.

The archive PNG is an approval/geometry reference, never a rendered tile source.
Neither this assembler nor its manifest is a live event mount.
"""
from collections import deque
from hashlib import sha256
from pathlib import Path
import io
import json
import sys
from PIL import Image, ImageDraw

import galar_approved_opening_b01 as approved
import galar_postwick_pilot as gon
import galar_postwick_v3_route1_pair as pair
import galar_route01_v3_recipe as r01
import galar_route01_v3_stage as prior

MID, W, H = 7022, 50, 72
NAME = "QA_Galar_Weald_7022_V2"
STEM = "22-slumbering-weald-v2"
REF = "afba0a498a201e47988aae85801aac0c7731a019"
PNG = "c306066e4f1e05e15bcf43c79003c2f683aa1c4e1653dc45c3146aa93338d7cd"
JSON = "903cb79b2d0d0e89b78d819c9cfd8017e49cabe0f85842e923149f4b54609b78"
WEALD_CAP, WEALD_STAND = (49, 66), (48, 66)
POST_CAP, POST_STAND = (0, 30), (1, 30)
TRACE_GRASS = ((996,2082,1121,2179),(738,1953,899,2048),(499,1600,626,1698),
               (801,1539,929,1601),(481,1408,642,1506),(226,1120,342,1185),
               (258,833,375,897),(1184,768,1282,835))
RIVER = ((514,0),(901,0),(1025,194),(932,383),(752,568),(738,727),(852,966),
         (988,1040),(1140,1035),(1239,1027),(1600,1272),(1600,1462),(1208,1276),
         (933,1310),(637,1184),(541,982),(513,715),(629,480),(581,401),(418,322),(385,128))
TRACKS = (
 ((1600,2145),(1281,2145),(1044,2077),(768,2050),(565,1910),(478,1750),(471,1548),
  (422,1110),(321,914),(317,773),(411,586),(544,555),(665,480)),
 ((479,1550),(725,1505),(958,1536),(1087,1396),(1055,1240),(1055,1153),(1261,1066),(1403,990)),
 ((230,938),(204,752),(330,788)),
 ((308,1160),(203,1061),(162,895),(218,736)),
 ((302,1156),(430,1093),(661,1034),(819,1021),(989,974),(1226,862),(1247,713),(1370,574))
)
BRIDGES = ((596,398,771,507),(501,989,831,1083),(983,1087,1126,1304))
TREES = ((85,161),(1500,163),(64,286),(285,262),(1150,259),(1489,285),(126,351),
         (79,416),(1272,413),(1149,517),(1500,546),(77,543),(191,645),(78,670),
         (961,675),(148,664),(72,808),(873,803),(1504,803),(81,935),(1507,931),
         (87,1061),(80,1190),(79,1315),(74,1448),(207,1475),(87,1570),(1262,1573),
         (1498,1565),(254,1699),(63,1687),(1410,1717),(1500,1731),(959,1796),
         (68,1826),(164,1862),(1373,1848),(1488,1835),(1178,1897),(68,1953),
         (352,1989),(1499,1954),(1024,2209),(79,2086),(172,2157),(77,2217))
STONE = ((118,84),(1452,72),(1000,86),(307,134),(1096,142),(217,143),(338,256),
         (1436,232),(1050,322),(1079,427),(1367,279),(1445,374),(215,388),(364,423),
         (224,535),(333,533),(1383,521),(1056,557),(851,646),(969,711),(807,778),
         (451,808),(1050,853),(1443,893),(466,1000),(1045,1048),(535,1139),(1432,1175),
         (561,1247),(586,1299),(823,1309),(1108,1482),(811,1397),(315,1466),(337,1528),
         (810,1662),(910,1653),(1384,1616),(1322,1696),(871,1764),(1060,1755),
         (882,1840),(629,1857),(751,1822),(1263,1828),(336,1834),(988,1872),(864,1916),
         (1090,1953),(268,1984),(1505,2027),(750,2158),(877,2128),(637,2068),(521,2035),
         (321,2203),(773,2208),(873,2257),(1045,2231),(421,2274),(624,2262),(400,2129))
DIRS = pair.MASK_STEPS

def digest(data):
    return sha256(data).hexdigest()

def check(ok, error):
    if not ok:
        raise ValueError(error)

def exact_inputs(art):
    meta = (art / f"{STEM}.json").read_bytes()
    src = (art / f"{STEM}.png").read_bytes()
    check(digest(meta) == JSON and digest(src) == PNG, "archive approval object changed")
    data = json.loads(meta)
    check(data["slug"] == "slumbering-weald" and data["versao_visual"] == "V2"
          and data["dimensoes_grade"] == [W,H] and data["tile_px"] == 32
          and data["sha256_imagem"] == PNG and data["geometria"]["encounter_grass_patches"] == 8
          and data["geometria"]["grass_rgss_id"] == 391, "wrong approval identity")
    im = Image.open(io.BytesIO(src)).convert("RGBA")
    check(im.size == (W*32,H*32) and im.getextrema()[3] == (255,255), "unexpected art format")
    return im

def traversable(pixel):
    r,g,b,_ = pixel
    return ((102<=r<=125 and 112<=g<=136 and 95<=b<=120 and b<=g and g-r<=22)
         or (abs(g-r)<7 and 135<=b<=184 and 138<=r<=175)
         or (130<=r<=205 and 63<=g<=145 and 45<=b<=114 and r-g>=28))

def distances(start, allowed):
    check(start in allowed, "missing walk start")
    q, found = deque([start]), {start:0}
    while q:
        x,y = q.popleft()
        for _,dx,dy,_ in DIRS:
            nxt = (x+dx,y+dy)
            if nxt in allowed and nxt not in found:
                found[nxt] = found[x,y]+1
                q.append(nxt)
    return found

def early_topology(im):
    envelopes = {(x,y) for x in range(W) for y in range(H)
        if any(x*32+31>=a and x*32<c and y*32+31>=b and y*32<d
               for a,b,c,d in TRACE_GRASS)}
    def coverage(x,y):
        return sum(traversable(im.getpixel((x*32+a,y*32+b)))
                   for a in range(8,25,4) for b in range(8,25,4))
    check(coverage(*WEALD_CAP)>=21 and coverage(*WEALD_STAND)>=21, "wrong southeast lip")
    visual = {(x,y) for y in range(26,H-1) for x in range(1,W-1) if coverage(x,y)>=9}
    reachable = distances(WEALD_STAND, visual - envelopes)
    check(len(reachable)==374, "approved dry corridor drift")
    check(all(p in reachable for p in [(14,40),(16,32),(24,32),(33,37),(33,42),(37,27)]),
          "lost approach, stone bridge or fallen log")
    check(all(p not in reachable for p in [(21,8),(20,14),(0,66),WEALD_CAP]+list(envelopes)),
          "early shrine, water edge or grass unexpectedly activated")
    flags = [[15]*W for _ in range(H)]
    for x,y in reachable:
        flags[y][x] = sum(bit for bit,dx,dy,_ in DIRS if (x+dx,y+dy) not in reachable)
    for y,row in enumerate(flags):
        for x,mask in enumerate(row):
            for bit,dx,dy,rev in DIRS:
                xx,yy = x+dx,y+dy
                check((bool(mask&bit)==bool(flags[yy][xx]&rev)) if 0<=xx<W and 0<=yy<H
                      else bool(mask&bit), "invalid cardinal leak")
    return flags, reachable, envelopes

def texture(canvas, raw):
    return pair.scene_tile(Image.new("RGBA", canvas),raw)

def render(donor):
    atlas = Image.open(io.BytesIO(donor)).convert("RGBA")
    size = W*32,H*32
    core = atlas.crop((32,0,64,32))
    dirt = atlas.crop((0,3360,32,3392))
    green = atlas.crop((224,0,256,32)) # exact visual tall grass 391; no terrain role
    base = texture(size,r01.tint(core,(112,200,160),(64,99,101),.89))
    wet = texture(size,r01.tint(core,(112,200,160),(86,123,135),.93))
    road = texture(size,r01.tint(dirt,(208,192,128),(108,120,109),.97))
    decor = Image.new("RGBA",size)
    props = Image.new("RGBA",size)
    water = Image.new("L",size); ImageDraw.Draw(water).polygon(RIVER,fill=255)
    decor.paste(wet,(0,0),water)
    glints = Image.new("RGBA",size)
    ripple = ImageDraw.Draw(glints)
    for y in range(0,size[1],11):
        for x in range((y*13)%64,size[0],79):
            if (x*11+y*19)%7 < 3:
                ripple.line((x,y,x+6+(x+y)%13,y),fill=(112,157,172,220),width=2)
    decor.alpha_composite(Image.composite(glints,Image.new("RGBA",size),water))
    trail = Image.new("L",size); t = ImageDraw.Draw(trail)
    for points in TRACKS:
        t.line(points,fill=255,width=104,joint="curve")
    from PIL import ImageChops, ImageFilter
    curb = ImageChops.subtract(trail.filter(ImageFilter.MaxFilter(13)),trail)
    decor.paste((91,109,103,255),(0,0),curb)
    decor.paste(road,(0,0),trail)
    draw = ImageDraw.Draw(decor)
    draw.ellipse((513,180,932,394),fill=(132,145,136),outline=(95,112,105),width=4)
    draw.rectangle((640,224,796,307),fill=(150,162,151),outline=(68,96,89),width=4)
    draw.rectangle((651,229,784,252),fill=(174,182,168))
    for x,y in ((545,257),(587,219),(823,224),(874,257)):
        draw.rectangle((x,y,x+20,y+42),fill=(142,162,151),outline=(90,116,107),width=3)
    draw.rectangle((633,318,793,406),fill=(164,179,169),outline=(104,122,114),width=5)
    for y in range(326,401,12):
        draw.line((637,y,790,y),fill=(199,211,195),width=2)
    for i,(a,b,c,d) in enumerate(BRIDGES):
        draw.rectangle((a,b,c-1,d-1),fill=((154,155,163) if i<2 else (170,121,91)))
        if i<2:
            for x in range(a+5,c,8):
                draw.line((x,b+5,x,d-5),fill=(111,116,128),width=2)
            for y in (b+2,d-5):
                draw.line((a,y,c-1,y),fill=(198,202,211),width=4)
        else:
            for y in range(b+5,d,8):
                draw.line((a+4,y,c-5,y),fill=(131,93,70),width=2)
            for x in (a+2,c-5):
                draw.line((x,b,x,d-1),fill=(223,160,113),width=4)
    for a,b,c,d in TRACE_GRASS:
        draw.rectangle((a,b,c-1,d-1),fill=(53,82,70))
        patch = texture((c-a-6,d-b-6),green)
        decor.alpha_composite(patch,(a+3,b+3))
    tree = atlas.crop((96,60*32,192,64*32))
    tree.putdata([((0,0,0,0) if a==255 and (r,g,b) in ((255,0,0),(255,255,255)) else (r,g,b,a))
                 for r,g,b,a in tree.get_flattened_data()])
    tree = tree.crop(tree.getbbox())
    tree = tree.resize((round(tree.width*87/tree.height),87),Image.Resampling.NEAREST)
    tree = r01.tint(tree,(128,208,96),(92,149,106),.80)
    rock = ImageDraw.Draw(props)
    for i,(x,y) in enumerate(STONE):
        a,b = 21+(i*17)%29,10+(i*11)%15
        rock.ellipse((x-a,y-b,x+a,y+b),fill=(31,50,54),outline=(26,42,43),width=5)
        rock.arc((x-a+5,y-b+4,x+a-5,y+b-2),185,352,fill=(52,83,90),width=3)
        rock.line((x-a//2,y+3,x-4,y,x+4,y-5,x+12,y+3,x+a//2,y+2),fill=(49,75,79),width=2)
    for x,y in sorted(TREES,key=lambda pt:pt[1]):
        left,top = x-tree.width//2,y-tree.height
        check(left>=0 and top>=0 and left+tree.width<=size[0] and y<=size[1], "clipped whole tree")
        props.alpha_composite(tree,(left,top))
    return [base,decor,props]

def stage(art, archive, out):
    approved.registry()
    key = "galar:swsh:slumbering_weald"
    root = gon.ROOT / "qa" / "mapid_lab"
    registry = json.loads((root/"extended_registry.json").read_bytes())["maps"]
    candidate = json.loads((root/"galar_lab_candidate.json").read_bytes())
    rows = [r for r in candidate["maps"] if r["id"]==MID or r["key"]==key]
    check([(k,r["owner"],r["state"]) for k,r in registry.items() if r.get("id")==MID]
          == [(key,"galar","reserved")] and len(rows)==1 and rows[0]["key"]==key
          and rows[0]["id"]==MID and rows[0]["state"]=="reference_only", "wrong Map7022 registry identity")
    official = exact_inputs(art)
    flags,dist,grass = early_topology(official)
    donor,role,tables = prior.palette_inputs(archive)
    # Independently rebuild the already verified west cap from the active Postwick recipe.
    raw_post = (art / "11-postwick-v3.json").read_bytes()
    from hashlib import sha1
    check(sha1(b"blob " + str(len(raw_post)).encode() + b"\0" + raw_post).hexdigest()
          == approved.PINS[7000][1], "wrong Postwick geometry revision")
    post_design = json.loads(raw_post)["geometria"]
    _, post_mask, _, _ = pair.paint_postwick(donor)
    _, post = pair.postwick_topology(post_design,post_mask)
    check(POST_STAND in set(map(tuple,post)) and POST_CAP not in set(map(tuple,post)),
          "proposed Postwick pair conflicts with approved mount")
    layers = render(donor)
    check(all(layers[2].getpixel((x*32+16,y*32+16))[3]==0 for x,y in dist),
          "a re-authored prop covers a dry standing cell")
    check(all((x,32) in dist for x in range(16,26))
          and all((33,y) in dist for y in range(35,41)), "bridge centerline not detached-walkable")
    raw, tileset, packed = pair.materialize(layers,flags,set(),role,tables,1,NAME)
    dims,data = gon.table_values(gon.loads(raw).attrs["@data"])
    attrs = tileset.attrs
    ps,pr,tg = [gon.table_values(attrs[key])[1] for key in ("@passages","@priorities","@terrain_tags")]
    check(len(set(data)-{0}) <= 3700 and packed.height < 15360 and dims==(3,W,H,3),
          "renderer surface budget exceeded")
    check(all(tg[v]==0 and not ps[v]&64 for v in set(data) if v),"visual grass gained encounter tag")
    check(sum(bool(v) for v in data[2*W*H:])>0 and all(data[:W*H]),"empty physical render planes")
    for x,y in dist:
        i=y*W+x
        check(all((ps[v]&15)==flags[y][x] for v in data[i::W*H] if v),"native directional mask changed")
    check(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT),
          "use a new runner scratch outside checkout")
    (out/"Data").mkdir(parents=True)
    (out/"Graphics"/"Tilesets").mkdir(parents=True)
    roles = gon.serialize([None,tileset])
    palette_png = r01.png(packed)
    (out/"Data"/"Map7022.rxdata").write_bytes(raw)
    (out/"Data"/"Tilesets.rxdata").write_bytes(roles)
    (out/"Graphics"/"Tilesets"/f"{NAME}.png").write_bytes(palette_png)
    # Names use outgoing cap/receiver roles, not a mounted transfer or story receipt.
    contract = {"type":"guarded-action-transfer-only","mounted":False,"requires_same_player_hop_outcome":True,
                "postwick":{"map":7000,"event_cap":POST_CAP,"standing":POST_STAND,"arrival_direction":6},
                "weald":{"map":7022,"event_cap":WEALD_CAP,"standing":WEALD_STAND,"arrival_direction":4}}
    report = {"schema":"galar-weald-approved-v2-detached-wire-v1","dimensions":[W,H],
              "archive_commit":REF,"archive_png_sha256":PNG,"palette_source":gon.PNG_SHA,
              "layer_sha256":[digest(layer.tobytes()) for layer in layers],
              "map_sha256":digest(raw),"roles_sha256":digest(roles),"atlas_sha256":digest(palette_png),
              "contacts":contract,"dry_cells":len(dist),"dry_steps_to_log":dist[(33,37)],
              "dry_steps_to_stone_bridge":dist[(24,32)],"visual_grass_envelopes":len(grass),
              "map_design_only":True,"events":0,"encounters":0,"native_game":False,"gameplay":False,
              "release":False,"same_region_warps_implemented":False,
              "geometry":"reference-traced, donor-material re-authoring; no original/approval image mosaic"}
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_WEALD_V2_STAGE_OK map=7022 dry_cells=374 event_count=0 encounter_count=0 "
          "all_outer_edges_sealed=true native_game=false installer=false")

if __name__ == "__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: galar_weald_v2_stage.py APPROVED_INPUT_DIR ORIGINAL_RAR NEW_QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
