"""Verify the exact approved R06 V1 against a detached Palais Lane source graph."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from base64 import b64decode
from gzip import decompress

W,H,MID=68,68,5111
PIN="20205a1ef79766b783b72add9989741ad46c3888"
PREIMAGE="2f3541f46ddcb26b4684b02cc9e887aacbe98369c02517848243d383074ff0e9"
PREVIEW="ef39b06604382ecd0debc24cb06cd8877d642a3f961e860600072b14fa7c48de"
CELLS="248ec4f98e99454ef358551f552f77884e13f5b5b1d7197cfd6790e26c3f4e5c"
RGB="5a320ec396873091e5e5b1594879811075e7b273774b86217516cd51e1434dcd"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
PORTS={"PARFUM_JARDIM":((38,0),(38,1)),"R07_LESTE":((38,67),(38,66))}
OLD={"PARFUM_JARDIM":((9,0),(9,1)),"R07_LESTE":((9,23),(9,22))}
FAR={"PARFUM_JARDIM":((15,28),(15,27)),"R07_LESTE":((10,0),(10,1))}
UNWIRED={(19,0),(56,0)}
SIDE_LANDINGS={(19,1),(56,1)}
TRAIL={"main","shadow"}
WALK=TRAIL|{"grass","tall","clear","wing"}


def sha(raw):
    return sha256(raw).hexdigest()


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def texture(obj,palette,raw):
    from qa.mapid_lab.kalos_r02_authored_kanto import encode,table,travel
    from qa.mapid_lab.kalos_r03_approved import resize_table
    payload=decompress(b64decode(Path(__file__).with_name("kalos_r06_v1_cells.gz.b64").read_bytes().strip(),validate=True))
    need(sha(payload)==CELLS and sha(raw)==ATLAS,"approved terrain or Kanto palette differs")
    plan=json.loads(payload)
    need(plan["id"]==MID and plan["size"]==[W,H],"incorrect route record")
    cells=plan["roles"]
    layers=deepcopy(plan["layers"])
    need(len(cells)==H and all(len(row)==W for row in cells) and
         len(layers)==3 and all(len(arr)==W*H for arr in layers) and not any(layers[2]),"layout dimensions changed")
    old=Image.open(BytesIO(raw)).convert("RGBA")
    need(old.size==(256,16064),"incorrect Kanto atlas")
    blocker=384+old.height//4
    owned=Image.new("RGBA",(256,old.height+32))
    owned.paste(old)
    used={blocker}
    canvas=Image.new("RGBA",(W*32,H*32),"#629377")
    for y,row in enumerate(cells):
        for x,role in enumerate(row):
            pos=x+y*W
            if role not in WALK or (x,y) in UNWIRED:
                layers[2][pos]=blocker
            for layer in layers:
                if not (tile:=layer[pos]):continue
                need(384<=tile<=blocker,"tile leaves appended atlas")
                used.add(tile)
                q,c=divmod(tile-384,8)
                canvas.alpha_composite(owned.crop((c*32,q*32,c*32+32,q*32+32)),(x*32,y*32))
    need(sha(canvas.convert("RGB").tobytes())==RGB,"rendered map differs from approved V3")
    attrs=obj.attrs
    need(table(attrs["@data"])[0]==(3,19,24,3) and not attrs["@encounter_list"],"different source terrain or encounters")
    pal=deepcopy(palette[attrs["@tileset_id"]]);slot=len(palette)
    graphic="QA_Kalos_Win_R06_Approved_V1"
    pal.attrs.update({"@id":slot,"@name":b"Kalos - Rota 6 V1","@tileset_name":graphic.encode()})
    size=384+owned.height//4
    passage=resize_table(pal,"@passages",size,{t:15 if t==blocker else 0 for t in used})
    resize_table(pal,"@priorities",size,dict.fromkeys(used,0))
    # The draft does not bind a new native encounter table to Map5111.
    resize_table(pal,"@terrain_tags",size,dict.fromkeys(used,0))
    dry={(x,y) for y,row in enumerate(cells) for x,v in enumerate(row)
         if all(not (passage[t]&15) for layer in layers if (t:=layer[x+y*W]))}
    need(dry=={(x,y) for y,row in enumerate(cells) for x,v in enumerate(row) if v in WALK}-UNWIRED,
         "main route collision or inactive side mouth differs")
    north,south=PORTS["PARFUM_JARDIM"][1],PORTS["R07_LESTE"][1]
    entrances={p[0] for p in PORTS.values()}
    greens={(x,y) for x,y in dry if cells[y][x]=="tall"}
    boundaries={p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}
    path={p for p in dry if cells[p[1]][p[0]] in TRAIL}-entrances
    need(boundaries==entrances and len(greens)==1061,"approved grass or sealed edge differs")
    need(travel(path,north).get(south)==travel(path,south).get(north)==65,
         "central path does not traverse 65 tiles each direction")
    need(all(not (SIDE_LANDINGS & set(travel(dry,p))) for p in (north,south)),
         "unwired Palace sides became reachable from the main trail")
    attrs.update({"@width":W,"@height":H,"@tileset_id":slot})
    encode(attrs["@data"],(3,W,H,3),(t for layer in layers for t in layer))
    out=BytesIO()
    owned.save(out,format="PNG")
    return [*palette,pal],graphic,out.getvalue()


def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r06-approved-") and not out.exists(),"private no-install stage required")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"source checkout mismatch")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_post_viola as post
    import kalos_camphrier as west
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,post,west)),"source imports escaped")
    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={x["symbol"]:x for x in catalog["maps"]}
    layouts=b.opening_layouts(camphrier=True)
    need(catalog["source"]==PIN and len(layouts)==20 and set(layouts)<=rows.keys(),"unexpected Camphrier graph")
    ids={s:rows[s]["id"] for s in layouts}
    need((ids["R06"],ids["PARFUM_JARDIM"],ids["R07_LESTE"])==(MID,5106,5112) and len(set(ids.values()))==20,
         "registered IDs do not match")
    need(rows["R06"]["geometry_sha256"]==PREIMAGE and
         sha(json.dumps(layouts["R06"]["local_tile_slots"],separators=(",",":")).encode())==PREIMAGE,"R06 source preimage differs")
    # Existing Decades QA marker, not an authored player-facing NPC sprite.
    marker="Object ball"
    sprite=(stock/f"Graphics/Characters/{marker}.png").read_bytes()
    need(sprite.startswith(bytes.fromhex("89504e470d0a1a0a")) and
         sha(sprite)=="749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d","pinned disposable actor marker differs")
    maps,ports={},{}
    for area,layout in layouts.items():
        obj,walkable=b.native_map(layout,sheets[layout["kanto_map_role"]])
        for g in (gates:=b.ports_for(area,layouts,walkable)):
            event,target=g["event"],g["target"]
            p=b.event_page(warp=(ids[target],*g["arrival"]),touch=True)
            p.attrs["@list"][0].attrs["@parameters"][4]=g["arrival_direction"]
            if (area,target)==("SANTALUNE","R04"):post.gate_r04(p)
            if (area,target) in west.GATES:west.apply_gate(p,west.GATES[area,target][0])
            x,y=g["trigger"]
            obj.attrs["@events"][event]=b.ruby("RPG::Event",id=event,x=x,y=y,name=b"Camphrier source passage",pages=[p])
            ports[area,target]=g
        post.bind_events(obj,area,walkable,gates,marker)
        west.bind_events(obj,area,walkable,gates,marker)
        maps[area]=obj
    prior=deepcopy(maps)
    need(len(ports)==38 and {p for p in ports if "R06" in p}==
         {("R06",a) for a in PORTS}|{(a,"R06") for a in PORTS},"unexpected route gate pair")
    obj=maps["R06"]
    need(set(obj.attrs["@events"])=={ports["R06",a]["event"] for a in PORTS},"R06 gains foreign events")
    oldname=palette[obj.attrs["@tileset_id"]].attrs["@tileset_name"].decode("ascii")
    palette2,graphic,png=texture(obj,palette,graphics[f"Graphics/Tilesets/{oldname}.png"])
    for neighbor,(threshold,landing) in PORTS.items():
        outbound,inbound=ports["R06",neighbor],ports[neighbor,"R06"]
        need((outbound["trigger"],tuple(inbound["arrival"]))==OLD[neighbor] and
             (inbound["trigger"],tuple(outbound["arrival"]))==FAR[neighbor],"unexpected canonical anchors")
        e=obj.attrs["@events"][outbound["event"]]
        e.attrs["@x"],e.attrs["@y"]=threshold
        guarding=maps[neighbor].attrs["@events"][inbound["event"]]
        (page,)=guarding.attrs["@pages"]
        ops=page.attrs["@list"]
        is_guarded=neighbor=="R07_LESTE"
        expected_codes=[111,201,0,411,355,0,412,0] if is_guarded else [201,0]
        need([c.attrs["@code"] for c in ops]==expected_codes and page.attrs["@trigger"]==1,
             "neighbor's event pages changed")
        if is_guarded:
            need(ops[0].attrs["@parameters"]==[12,b"BlueKalosCamphrier.r06_open?"] and
                 ops[4].attrs["@parameters"]==[b"BlueKalosCamphrier.r06_blocked"],"Shabboneau prerequisite changed")
        idx=1 if is_guarded else 0
        expect=[0,MID,*OLD[neighbor][1],inbound["arrival_direction"],0]
        need(ops[idx].attrs["@parameters"]==expect,"neighbor warp not exact")
        ops[idx].attrs["@parameters"][2:4]=list(landing)
        checked=deepcopy(maps[neighbor])
        revert,=checked.attrs["@events"][inbound["event"]].attrs["@pages"]
        revert.attrs["@list"][idx].attrs["@parameters"]=expect
        need(checked==prior[neighbor],"unrelated neighbor data changed")
        old_out,=prior["R06"].attrs["@events"][outbound["event"]].attrs["@pages"]
        new_out,=e.attrs["@pages"]
        need(old_out==new_out and new_out.attrs["@list"][0].attrs["@parameters"]==
             [0,ids[neighbor],*FAR[neighbor][1],outbound["arrival_direction"],0],"outbound transition data changed")
    need(palette2[:-1]==palette and len(palette2)==len(palette)+1,"palette touched unrelated routes")
    out.mkdir()
    for area,stage_map in maps.items():
        if area not in {"R06","PARFUM_JARDIM","R07_LESTE"}:
            need(stage_map==prior[area],"unrelated map changed")
        data=b.serialize(stage_map,b.EVENT_CLASSES)
        need(b.loads(data)==stage_map,"map round-trip mismatch")
        with (out/f"Map{ids[area]}.rxdata").open("xb") as f:f.write(data)
    blob=b.serialize(palette2)
    need(b.loads(blob)==palette2,"palette round-trip mismatch")
    (out/"Tilesets.rxdata").write_bytes(blob)
    (out/f"{graphic}.png").write_bytes(png)
    print("KALOS_R06_APPROVED_V1_PALAIS_QA_OK "+json.dumps({
        "map":MID,"size":[W,H],"maps":20,"reciprocal_passages":4,"shabboneau_gate_preserved":True,"side_mouths_inactive":2,"ledges_added":0,
        "grass_cells":1061,"dry_steps_each_way":65,"preview_sha256":PREVIEW,"render_rgb_sha256":RGB,
        "native":False,"release":False,
    },sort_keys=True))


if __name__=="__main__":
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
