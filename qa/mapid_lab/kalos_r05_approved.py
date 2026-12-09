"""Verify the exact approved R05 V3 against a detached Camphrier source graph."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from qa.mapid_lab.kalos_r05_approved_art import authored_tiles

W,H,MID=65,40,5110
PIN="20205a1ef79766b783b72add9989741ad46c3888"
PREIMAGE="e156f731953c22ca5b269708c98f4e6a890d44abfffcb7baa7c836e826de19cf"
PREVIEW="71d8cddcd311fbb00d912ffc6296a9f5a7ff3303a8b88104cec5c8e5d56dfd64"
CELLS="14b2d4759913a866882cf737b263061eea8c9bfb3b94b23fe39f77c65546356e"
RGB="73d13e98038a5f0b536d26beea997ae91b2fd78c82305d6018c5aeb99ffbb9e6"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
PORTS={"CAMPHRIER":((0,37),(1,37)),"LUMIOSE_SUL":((64,13),(63,13))}
OLD={"CAMPHRIER":((0,14),(1,14)),"LUMIOSE_SUL":((34,15),(33,15))}
FAR={"CAMPHRIER":((32,14),(31,14)),"LUMIOSE_SUL":((0,18),(1,18))}
TRAIL={"sand","paved","steps"}
WALK=TRAIL|{"grass","tall","deep_tall","flower","park"}


def sha(raw):
    return sha256(raw).hexdigest()


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def texture(obj,palette,raw):
    from qa.mapid_lab.kalos_r02_authored_kanto import encode,table,travel
    from qa.mapid_lab.kalos_r03_approved import resize_table
    payload=Path(__file__).with_name("kalos_r05_v3_cells.json").read_bytes()
    need(sha(payload)==CELLS and sha(raw)==ATLAS,"approved terrain or Kanto palette differs")
    plan=json.loads(payload)
    need((plan["map_id"],plan["width"],plan["height"],plan["role"])==(MID,W,H,5),"incorrect route record")
    cells=plan["semantic_rows"]
    layers=deepcopy(plan["layers"])
    need(len(cells)==H and all(len(row)==W for row in cells) and
         len(layers)==3 and all(len(arr)==W*H for arr in layers) and not any(layers[2]),"layout dimensions changed")
    old=Image.open(BytesIO(raw)).convert("RGBA")
    need(old.size==(256,16064),"incorrect Kanto atlas")
    first=384+old.height//4
    derived=authored_tiles(old)
    ids=plan["virtual_tiles"]
    need(ids==sorted(set(ids)) and ids and set(ids)<=derived.keys() and
         set(ids)=={k for layer in layers for k in layer if k>=5000},"virtual palette inventory differs")
    owned=Image.new("RGBA",(256,old.height+32*((len(ids)+8)//8)))
    owned.paste(old)
    remap={t:first+i for i,t in enumerate(ids)}
    blocker=first+len(ids)
    for i,t in enumerate(ids):
        owned.paste(derived[t],(i%8*32,old.height+i//8*32))
    need(owned.crop((0,0,*old.size)).tobytes()==old.tobytes(),"unrelated atlas pixels changed")
    used={blocker}
    canvas=Image.new("RGBA",(W*32,H*32),"#172720")
    for y,row in enumerate(cells):
        for x,role in enumerate(row):
            pos=x+y*W
            if role not in WALK:
                layers[2][pos]=blocker
            for layer in layers:
                k=layer[pos]
                if not k:continue
                tile=k if k==blocker else remap.get(k,k)
                need(384<=tile<=blocker,"tile leaves appended atlas")
                layer[pos]=tile;used.add(tile)
                q,c=divmod(tile-384,8)
                canvas.alpha_composite(owned.crop((c*32,q*32,c*32+32,q*32+32)),(x*32,y*32))
    need(sha(canvas.convert("RGB").tobytes())==RGB,"rendered map differs from approved V3")
    attrs=obj.attrs
    need(table(attrs["@data"])[0]==(3,35,24,3) and not attrs["@encounter_list"],"different source terrain or encounters")
    pal=deepcopy(palette[attrs["@tileset_id"]]);slot=len(palette)
    graphic="QA_Kalos_Win_R05_Approved_V3"
    pal.attrs.update({"@id":slot,"@name":b"Kalos - Rota 5 V3","@tileset_name":graphic.encode()})
    size=384+owned.height//4
    passage=resize_table(pal,"@passages",size,{t:15 if t==blocker else 0 for t in used})
    resize_table(pal,"@priorities",size,dict.fromkeys(used,0))
    # The draft does not bind a new native encounter table to Map5110.
    resize_table(pal,"@terrain_tags",size,dict.fromkeys(used,0))
    dry={(x,y) for y,row in enumerate(cells) for x,v in enumerate(row)
         if all(not (passage[t]&15) for layer in layers if (t:=layer[x+y*W]))}
    need(dry=={(x,y) for y,row in enumerate(cells) for x,v in enumerate(row) if v in WALK},"passage does not match V3")
    west,east=PORTS["CAMPHRIER"][1],PORTS["LUMIOSE_SUL"][1]
    entrances={p[0] for p in PORTS.values()}
    greens={(x,y) for x,y in dry if cells[y][x] in ("tall","deep_tall")}
    terrain={(x,y) for y,row in enumerate(cells) for x,v in enumerate(row) if v!="void"}
    boundaries={(x,y) for x,y in terrain if {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}-terrain}
    need(dry&boundaries==entrances and len(greens)==189,"approved grass/cutaway edge inventory differs")
    path={p for p in dry if cells[p[1]][p[0]] in TRAIL}-entrances
    need(travel(path,west).get(east)==travel(path,east).get(west)==92 and
         set(travel(dry,west))==dry and east in travel(dry-greens,west),"dry route direction, park access or grass bank unreachable")
    attrs.update({"@width":W,"@height":H,"@tileset_id":slot})
    encode(attrs["@data"],(3,W,H,3),(t for layer in layers for t in layer))
    out=BytesIO()
    owned.save(out,format="PNG")
    return [*palette,pal],graphic,out.getvalue()


def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r05-approved-") and not out.exists(),"private no-install stage required")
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
    need((ids["R05"],ids["CAMPHRIER"],ids["LUMIOSE_SUL"])==(MID,5022,5099) and len(set(ids.values()))==20,
         "registered IDs do not match")
    need(rows["R05"]["geometry_sha256"]==PREIMAGE and
         sha(json.dumps(layouts["R05"]["local_tile_slots"],separators=(",",":")).encode())==PREIMAGE,"R05 source preimage differs")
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
    need(len(ports)==38 and {p for p in ports if "R05" in p}==
         {("R05",a) for a in PORTS}|{(a,"R05") for a in PORTS},"unexpected route gate pair")
    obj=maps["R05"]
    need(set(obj.attrs["@events"])=={ports["R05",a]["event"] for a in PORTS},"R05 gains foreign events")
    oldname=palette[obj.attrs["@tileset_id"]].attrs["@tileset_name"].decode("ascii")
    palette2,graphic,png=texture(obj,palette,graphics[f"Graphics/Tilesets/{oldname}.png"])
    for neighbor,(threshold,landing) in PORTS.items():
        outbound,inbound=ports["R05",neighbor],ports[neighbor,"R05"]
        need((outbound["trigger"],tuple(inbound["arrival"]))==OLD[neighbor] and
             (inbound["trigger"],tuple(outbound["arrival"]))==FAR[neighbor],"unexpected canonical anchors")
        e=obj.attrs["@events"][outbound["event"]]
        e.attrs["@x"],e.attrs["@y"]=threshold
        guarding=maps[neighbor].attrs["@events"][inbound["event"]]
        (page,)=guarding.attrs["@pages"]
        ops=page.attrs["@list"]
        is_lumiose=neighbor=="LUMIOSE_SUL"
        expected_codes=[111,201,0,411,355,0,412,0] if is_lumiose else [201,0]
        need([c.attrs["@code"] for c in ops]==expected_codes and page.attrs["@trigger"]==1,
             "neighbor's event pages changed")
        if is_lumiose:
            need(ops[0].attrs["@parameters"]==[12,b"BlueKalosCamphrier.r05_open?"] and
                 ops[4].attrs["@parameters"]==[b"BlueKalosCamphrier.r05_blocked"],"Sycamore prerequisite changed")
        idx=1 if is_lumiose else 0
        expect=[0,MID,*OLD[neighbor][1],inbound["arrival_direction"],0]
        need(ops[idx].attrs["@parameters"]==expect,"neighbor warp not exact")
        ops[idx].attrs["@parameters"][2:4]=list(landing)
        checked=deepcopy(maps[neighbor])
        revert,=checked.attrs["@events"][inbound["event"]].attrs["@pages"]
        revert.attrs["@list"][idx].attrs["@parameters"]=expect
        need(checked==prior[neighbor],"unrelated neighbor data changed")
        old_out,=prior["R05"].attrs["@events"][outbound["event"]].attrs["@pages"]
        new_out,=e.attrs["@pages"]
        need(old_out==new_out and new_out.attrs["@list"][0].attrs["@parameters"]==
             [0,ids[neighbor],*FAR[neighbor][1],outbound["arrival_direction"],0],"outbound transition data changed")
    need(palette2[:-1]==palette and len(palette2)==len(palette)+1,"palette touched unrelated routes")
    out.mkdir()
    for area,stage_map in maps.items():
        if area not in {"R05","LUMIOSE_SUL","CAMPHRIER"}:
            need(stage_map==prior[area],"unrelated map changed")
        data=b.serialize(stage_map,b.EVENT_CLASSES)
        need(b.loads(data)==stage_map,"map round-trip mismatch")
        with (out/f"Map{ids[area]}.rxdata").open("xb") as f:f.write(data)
    blob=b.serialize(palette2)
    need(b.loads(blob)==palette2,"palette round-trip mismatch")
    (out/"Tilesets.rxdata").write_bytes(blob)
    (out/f"{graphic}.png").write_bytes(png)
    print("KALOS_R05_APPROVED_V3_CAMPHRIER_QA_OK "+json.dumps({
        "map":MID,"size":[W,H],"maps":20,"reciprocal_passages":4,"sycamore_gate_preserved":True,
        "grass_cells":189,"dry_steps_each_way":92,"preview_sha256":PREVIEW,"render_rgb_sha256":RGB,
        "native":False,"release":False,
    },sort_keys=True))


if __name__=="__main__":
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
