"""Mount the approved R04 V2 in a fresh post-Viola fixture, not the release."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image

ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
DATA="104affe1c6bbfdcbd6b0f3d5bf7568d46a3ed75dcedf8491d59a950d530ee97d"
RGB="d940848b56eceedd8655bc64fce4a10ca50eb20b06da14b7e3ba25925e0dda6d"
PREVIEW="47a82dd75e501ef5c9e531564de0ebb8281147e0597ae955f98dabb21d23b932"
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOMETRY="2f5c9b7c412e9b3ee22698d079d626d5ac92b4981d524c1e81b1fb8322ce4910"
W,H=31,56
WALK={"grass","walk","pave","stair","flower"}
ACTORS={301:((12,4),b"KALOS_SINA"),302:((18,4),b"KALOS_DEXIO")}
ID=5109


def sha(raw):
    return sha256(raw).hexdigest()


def need(condition,msg):
    if not condition:
        raise ValueError(msg)


def texture(route,palette,art_raw):
    from qa.mapid_lab.kalos_r02_authored_kanto import encode,table,travel
    from qa.mapid_lab.kalos_r03_approved import resize_table
    src=Path(__file__).with_name("kalos_r04_v2_cells.json").read_bytes()
    need(sha(src)==DATA and sha(art_raw)==ATLAS,"approved cells or Kanto paletted art differs")
    plan=json.loads(src)
    need((plan["map_id"],plan["width"],plan["height"],plan["role"])==(ID,W,H,5),"wrong approved tile geometry")
    layers,roles=deepcopy(plan["layers"]),plan["semantic_rows"]
    need(len(layers)==3 and all(len(arr)==W*H for arr in layers) and not any(layers[2]) and
         len(roles)==H and all(len(row)==W for row in roles),"wrong approved tile layers")
    original=Image.open(BytesIO(art_raw)).convert("RGBA")
    need(original.size==(256,16064),"wrong Kanto atlas size")
    flower=384+original.height//4
    blocked=flower+1
    art=Image.new("RGBA",(256,original.height+32))
    art.paste(original)
    by,bx=divmod(415-384,8)
    art.paste(original.crop((bx*32,by*32,bx*32+32,by*32+32)),(0,original.height))
    mask=Image.new("RGBA",(W*32,H*32))
    used={flower,blocked}
    encounter=set()
    for y,row in enumerate(roles):
        for x,role in enumerate(row):
            i=x+y*W
            if role=="flower":
                need(layers[1][i]==415,"flower alias must be pixel-identical")
                layers[1][i]=flower
                encounter.add((x,y))
            if role not in WALK:
                layers[2][i]=blocked
            for layer in layers:
                if t:=layer[i]:
                    need(384<=t<=blocked,"tile leaves the local atlas")
                    used.add(t)
                    iy,ix=divmod(t-384,8)
                    mask.alpha_composite(art.crop((ix*32,iy*32,ix*32+32,iy*32+32)),(32*x,32*y))
    need(sha(mask.convert("RGB").tobytes())==RGB,"game render differs from exact approved V2")
    need(len(encounter)==48 and sum(x=="tree" for row in roles for x in row)==16*12,"encounter/trees not approved V2")
    attrs=route.attrs
    need(table(attrs["@data"])[0]==(3,31,33,3),"not the original R04 terrain")
    clone=deepcopy(palette[attrs["@tileset_id"]])
    slot=len(palette)
    atlas_name="QA_Kalos_Win_R04_Approved_V2"
    clone.attrs.update({"@id":slot,"@name":b"Kalos - Rota 4 V2","@tileset_name":atlas_name.encode()})
    extent=384+art.height//4
    flags=resize_table(clone,"@passages",extent,{t:(15 if t==blocked else 0) for t in used})
    tags=resize_table(clone,"@terrain_tags",extent,{t:(2 if t==flower else 0) for t in used})
    resize_table(clone,"@priorities",extent,dict.fromkeys(used,0))
    dry={(x,y) for y in range(H) for x in range(W) if all(not flags[t]&15 for layer in layers if (t:=layer[x+y*W]))}
    need(dry=={(x,y) for y,row in enumerate(roles) for x,role in enumerate(row) if role in WALK},"unexpected collision semantics")
    need(encounter=={(x,y) for x,y in dry if any(tags[t]==2 for layer in layers if (t:=layer[x+y*W]))},
         "decorative flowers must not acquire encounter behavior")
    edges={p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}
    need(edges=={(15,0),(15,55)} and {p for p,_ in ACTORS.values()}<=dry,"bad border or actor collision")
    road={p for p in dry if roles[p[1]][p[0]] in {"walk","pave","stair"}}-edges-{p for p,_ in ACTORS.values()}
    for side in (-1,1):
        usable={p for p in road if side*(p[0]-15)>0 or p[1] not in range(22,27)}
        need(travel(usable,(15,54)).get((15,1))==travel(usable,(15,1)).get((15,54))==61,
             "one direction cannot reach both gateways without encounters")
    attrs.update({"@tileset_id":slot,"@width":W,"@height":H})
    encode(attrs["@data"],(3,W,H,3),(t for layer in layers for t in layer))
    png=BytesIO()
    art.save(png,format="PNG")
    return [*palette,clone],atlas_name,png.getvalue()


def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r04-approved-") and not out.exists(),"private output expected")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source revision")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as bundle
    import kalos_post_viola as post
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,bundle,post)),"untrusted source import")
    sheets,graphics,tiles=standalone.palettes(frlg,bundle.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=bundle.loads(tiles)
    registry=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    need(registry["source"]==PIN,"candidate changed")
    rows={row["symbol"]:row for row in registry["maps"]}
    need(rows["R04"]["id"]==ID and rows["LUMIOSE_SUL"]["id"]==5099 and rows["SANTALUNE"]["id"]==5008 and
         rows["R04"]["geometry_sha256"]==GEOMETRY,"MapID collision or identity drift")
    layouts=bundle.opening_layouts(post_viola=True)
    need(len(layouts)==14 and set(layouts)<=rows.keys(),"wrong post-Viola source scope")
    ids={area:rows[area]["id"] for area in layouts}
    need(len(set(ids.values()))==14,"duplicate ID")
    need(sha(json.dumps(layouts["R04"]["local_tile_slots"],separators=(",",":")).encode())==GEOMETRY,
         "not the exact source layout fixed in the registry")
    # Existing Decades QA marker, not an authored player-facing NPC sprite.
    marker="Object ball"
    sprite=(stock/f"Graphics/Characters/{marker}.png").read_bytes()
    need(sprite.startswith(bytes.fromhex("89504e470d0a1a0a")) and
         sha(sprite)=="749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d","pinned disposable actor marker differs")
    maps,ports={},{}
    for area,spec in layouts.items():
        sheet=sheets[spec["kanto_map_role"]]
        if area=="R04":
            spec,sheet,grass=bundle.grass_layout(area,spec,sheet)
            need(grass["count"]==48,"source does not have the expected encounters")
        obj,ground=bundle.native_map(spec,sheet)
        gates=bundle.ports_for(area,layouts,ground)
        for gate in gates:
            e,target=gate["event"],gate["target"]
            p=bundle.event_page(warp=(ids[target],*gate["arrival"]),touch=True)
            p.attrs["@list"][0].attrs["@parameters"][4]=gate["arrival_direction"]
            if (area,target)==("SANTALUNE","R04"):
                post.gate_r04(p)
            pos=gate["trigger"]
            obj.attrs["@events"][e]=bundle.ruby("RPG::Event",id=e,x=pos[0],y=pos[1],name=b"Kalos route passage",pages=[p])
            ports[area,target]=(e,gate)
        post.bind_events(obj,area,ground,gates,marker)
        maps[area]=obj
    original=deepcopy(maps)
    need(len(ports)==26 and {pair for pair in ports if "R04" in pair}==
         {("R04","SANTALUNE"),("R04","LUMIOSE_SUL"),("SANTALUNE","R04"),("LUMIOSE_SUL","R04")},"gateway graph changed")
    obj=maps["R04"]
    for eid,(pos,name) in ACTORS.items():
        a=obj.attrs["@events"][eid].attrs
        need((a["@x"],a["@y"])==pos and a["@name"]==name,"actor identity or coordinates changed")
    oldname=palette[obj.attrs["@tileset_id"]].attrs["@tileset_name"].decode("ascii")
    pal,name,png=texture(obj,palette,graphics[f"Graphics/Tilesets/{oldname}.png"])
    se,sg=ports["R04","SANTALUNE"]
    ne,ng=ports["SANTALUNE","R04"]
    event=obj.attrs["@events"][se]
    guarded=maps["SANTALUNE"].attrs["@events"][ne]
    p,=guarded.attrs["@pages"]
    commands=p.attrs["@list"]
    need(sg["trigger"]==(15,32) and tuple(ng["arrival"])==(15,31) and
         [op.attrs["@code"] for op in commands]==[111,201,0,411,355,0,412,0] and
         commands[0].attrs["@parameters"]==[12,b"BlueKalosPostViola.r04_open?"] and
         commands[1].attrs["@parameters"][1:4]==[ID,15,31],"pre-Viola guard differs")
    event.attrs["@y"]=55
    commands[1].attrs["@parameters"][3]=54
    expected_north=ports["R04","LUMIOSE_SUL"][0]
    old_lum=original["LUMIOSE_SUL"]
    for actor in ACTORS:
        need(obj.attrs["@events"][actor]==original["R04"].attrs["@events"][actor],"guard actor scripts changed")
    need(obj.attrs["@events"][expected_north]==original["R04"].attrs["@events"][expected_north]
         and maps["LUMIOSE_SUL"]==old_lum and pal[:-1]==palette and len(pal)==len(palette)+1,
         "north gate, city or unrelated palette changed")
    repaired=deepcopy(maps["SANTALUNE"])
    fixed_page,=repaired.attrs["@events"][ne].attrs["@pages"]
    fixed_page.attrs["@list"][1].attrs["@parameters"][3]=31
    need(repaired==original["SANTALUNE"],"more than one Santalune arrival field changed")
    out.mkdir()
    files={f"Map{ids[k]}.rxdata":bundle.serialize(m,bundle.EVENT_CLASSES) for k,m in maps.items()}
    for k,m in maps.items():
        need(bundle.loads(files[f"Map{ids[k]}.rxdata"])==m,"map Marshal round-trip differs")
        if k not in ("R04","SANTALUNE"):
            need(m==original[k],"unrelated map changed")
    files["Tilesets.rxdata"]=bundle.serialize(pal)
    need(bundle.loads(files["Tilesets.rxdata"])==pal,"palette Marshal round-trip differs")
    files[name+".png"]=png
    for file,data in files.items():
        with (out/file).open("xb") as f:
            f.write(data)
    print("KALOS_R04_APPROVED_V2_POST_VIOLA_QA_OK "+json.dumps({
        "map":ID,"size":[W,H],"recipe_maps":14,"guarded_passages":4,"actors_unchanged":len(ACTORS),
        "encounter_cells":48,"walk_steps_each_direction":61,"displayed_sha256":PREVIEW,
        "mounted_rgb_sha256":RGB,"native":False,"release":False,
    },sort_keys=True))


if __name__=="__main__":
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
