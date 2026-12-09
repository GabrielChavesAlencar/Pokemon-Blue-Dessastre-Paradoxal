"""Isolated 21-map validation of the approved east/west R07 V3 terrain."""
from base64 import b64decode
from copy import deepcopy
from gzip import decompress
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from qa.mapid_lab.kalos_r06_approved import need, PIN, ATLAS
from qa.mapid_lab.kalos_r02_authored_kanto import encode, travel
from qa.mapid_lab.kalos_r03_approved import resize_table

CELLS="a0ad39f2138dc6e53d0d9787d72128317542437c6b7fae5e1307cab8aaa9b23e"
RGB="549bedf89566459f311ea9fb2f5bed86f24dd8e479e5db0d65543f5e6f24dc46"
PREVIEW="ab1d47c78d3b9b806b3c2705151445995a9410071904f0dbc97a6f0c927e9ff8"
SHA=lambda x:sha256(x).hexdigest()
MAP_RGB={'R07_LESTE': 'c4cbe3ca1058a2bf0c6c679f12d686025014be5b99d0dbef6555394d33dedd55', 'R07_OESTE': '8f57447f91403dff7dfdf369a9814a642214969e83e0ad85b7d59dcab8ff7807'}
E,W="R07_LESTE","R07_OESTE"
SHAPES={E:(37,36),W:(111,52)}
OLD={
 E:{"R06":((10,0),(10,1)), "CAMPHRIER":((20,9),(19,9)), W:((0,9),(1,9))},
 W:{E:((36,11),(35,11))},
}
PORT={
 E:{"R06":((14,0),(14,1)), "CAMPHRIER":((36,20),(35,20)), W:((0,20),(1,20))},
 W:{E:((110,20),(109,20))},
}
ACTORS={E:{401:((6,8),(2,19)),501:((6,9),(2,21))},W:{501:((4,13),(25,22))}}
WALK={"grass","sand","paving","bridge"}
SEALED={E:{(16,29)},W:{(19,20),(2,34),(49,16),(99,15)}}


def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r07-approved-") and not out.exists(),"private QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"source commit differs")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_post_viola as post
    import kalos_camphrier as cam
    import kalos_route_seven as seven
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,post,cam,seven)),"wrong source imports")
    s=(stock/"Graphics/Characters/Object ball.png").read_bytes()
    need(SHA(s)=="749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d","wrong fixture marker")
    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    layouts=b.opening_layouts(route_seven=True)
    ids={row["symbol"]:row["id"] for row in catalog["maps"] if row["symbol"] in layouts}
    need(catalog["source"]==PIN and set(ids)==set(layouts) and len(set(ids.values()))==21,"unexpected bridge graph")
    need((ids[E],ids[W],ids["R06"],ids["CAMPHRIER"])==(5112,5113,5111,5022),"wrong graph IDs")
    later=b.opening_layouts(connecting=True)
    need({k:(v["event"],v["trigger"],v["standing"]) for k,v in later[W]["links"].items()}==
        {E:(1,[36,11],[35,11]),"BATTLE_CHATEAU":(2,[21,5],[21,6]),"CAVERNA_CONEXAO":(3,[0,13],[1,13])},
        "later west-bank source ownership changed")
    maps,gates={},{}
    for area,layout in layouts.items():
        obj,walk=b.native_map(layout,sheets[layout["kanto_map_role"]])
        ports=b.ports_for(area,layouts,walk)
        for g in ports:
            target=g["target"]
            p=b.event_page(warp=(ids[target],*g["arrival"]),touch=True)
            p.attrs["@list"][0].attrs["@parameters"][4]=g["arrival_direction"]
            if (area,target)==("SANTALUNE","R04"):post.gate_r04(p)
            if (area,target) in cam.GATES:cam.apply_gate(p,cam.GATES[area,target][0])
            if (area,target)==seven.BRIDGE:seven.apply_gate(p)
            x,y=g["trigger"]
            i=g["event"]
            obj.attrs["@events"][i]=b.ruby("RPG::Event",id=i,x=x,y=y,name=b"Owned Kalos passage",pages=[p])
            gates[area,target]=g
        post.bind_events(obj,area,walk,ports,"Object ball")
        cam.bind_events(obj,area,walk,ports,"Object ball")
        seven.bind_events(obj,area,walk,ports,"Object ball")
        maps[area]=obj
    prior=deepcopy(maps)
    payload=decompress(b64decode(Path(__file__).with_name("kalos_r07_v3_cells.gz.b64").read_bytes().strip(),validate=True))
    need(SHA(payload)==CELLS,"approved cells differ")
    plan=json.loads(payload)
    need(set(plan)=={"5112","5113","virtual_tiles"} and not plan["virtual_tiles"],"foreign map or cave tiles")
    raw=graphics["Graphics/Tilesets/"+palette[maps[E].attrs["@tileset_id"]].attrs["@tileset_name"].decode()+".png"]
    need(SHA(raw)==ATLAS and maps[E].attrs["@tileset_id"]==maps[W].attrs["@tileset_id"],"wrong Kanto role")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    need(atlas.size==(256,16064),"wrong atlas dimensions")
    blocker=384+atlas.height//4
    sheet=Image.new("RGBA",(256,atlas.height+32))
    sheet.paste(atlas)
    canvas=Image.new("RGBA",(148*32,55*32),"#44765e")
    used={blocker}
    dry={}
    for area in (W,E):
        width,height=SHAPES[area]
        item=plan[str(ids[area])]
        layers=item["layers"]
        roles=item["roles"]
        need(item["size"]==[width,height] and len(roles)==height and all(len(r)==width for r in roles)
            and len(layers)==3 and all(len(a)==width*height for a in layers) and not any(layers[2]),"wrong approved layout")
        cache={}
        x0=111 if area==E else 0
        dry[area]={(x,y) for y,row in enumerate(roles) for x,kind in enumerate(row) if kind in WALK}
        need(not SEALED[area]&dry[area],"inactive access is walkable")
        for y in range(height):
            for x in range(width):
                i=x+y*width
                for layer in layers:
                    if not (t:=layer[i]):continue
                    need(384<=t<blocker,"foreign palette tile")
                    if t not in cache:
                        q,c=divmod(t-384,8)
                        cache[t]=atlas.crop((c*32,q*32,c*32+32,q*32+32))
                    canvas.alpha_composite(cache[t],((x0+x)*32,y*32))
                    used.add(t)
                if (x,y) not in dry[area]:layers[2][i]=blocker
        obj=maps[area]
        need(not obj.attrs["@encounter_list"],"encounter payload changed")
        obj.attrs.update({"@width":width,"@height":height,"@tileset_id":len(palette)})
        encode(obj.attrs["@data"],(3,width,height,3),(t for l in layers for t in l))
        portals={p for pair in PORT[area].values() for p in pair}
        for i,(oldpos,newpos) in ACTORS[area].items():
            event=obj.attrs["@events"][i]
            need((event.attrs["@x"],event.attrs["@y"])==oldpos and newpos in dry[area]-portals,"unexpected actor position")
            event.attrs["@x"],event.attrs["@y"]=newpos
            dry[area].remove(newpos)
        need(set(obj.attrs["@events"])==set(ACTORS[area])|{gates[area,k]["event"] for k in PORT[area]},"unexpected map events")
        need(portals<=dry[area],"blocked authorized portal")
    for area,(width,height) in SHAPES.items():
        x0=111 if area==E else 0
        need(SHA(canvas.crop((32*x0,0,32*(x0+width),32*height)).convert("RGB").tobytes())==MAP_RGB[area],"render differs from V3")
    for area in (E,W):
        for neighbor,(trigger,landing) in PORT[area].items():
            g=gates[area,neighbor]
            need((g["trigger"],g["standing"])==OLD[area][neighbor],"source portal moved")
            e=maps[area].attrs["@events"][g["event"]]
            e.attrs["@x"],e.attrs["@y"]=trigger
            rg=gates[neighbor,area]
            inbound=maps[neighbor].attrs["@events"][rg["event"]]
            page,=inbound.attrs["@pages"]
            ops=page.attrs["@list"]
            guard=("BlueKalosRouteSeven.bridge_open?" if (neighbor,area)==seven.BRIDGE else None)
            codes=[c.attrs["@code"] for c in ops]
            need(codes==([111,201,0,411,355,0,412,0] if guard else [201,0]),"inbound command order changed")
            if guard:need(ops[0].attrs["@parameters"]==[12,guard.encode()],"progression guard changed")
            ev=ops[int(bool(guard))].attrs["@parameters"]
            need(ev==[0,ids[area],*OLD[area][neighbor][1],rg["arrival_direction"],0],"source inbound landing differs")
            facing=b.ARRIVAL_DIRECTION[tuple(b-a for a,b in zip(trigger,landing))]
            ev[2:5]=[*landing,facing]
    q=maps[E].attrs["@events"][gates[E,"R06"]["event"]].attrs["@pages"][0].attrs["@list"]
    need(q[0].attrs["@parameters"]==[12,b"BlueKalosCamphrier.r06_open?"],"R06 prerequisite lost")
    need((109,20) in travel(dry[W],(3,34)) and (14,1) in travel(dry[E],(35,20)),"approach path obstructed")
    need((1,20) in travel(dry[E],(35,20)),"bridge approach obstructed")
    pal=deepcopy(palette[maps["CAMPHRIER"].attrs["@tileset_id"]])
    graphic="QA_Kalos_Win_R07_Approved_V3"
    pal.attrs.update({"@id":len(palette),"@name":b"Kalos - Rota 7 V3","@tileset_name":graphic.encode()})
    full=384+sheet.height//4
    resize_table(pal,"@passages",full,{t:15 if t==blocker else 0 for t in used})
    resize_table(pal,"@priorities",full,dict.fromkeys(used,0))
    resize_table(pal,"@terrain_tags",full,dict.fromkeys(used,0))
    out.mkdir()
    for area,obj in maps.items():
        if area not in (E,W,"R06","CAMPHRIER"):need(obj==prior[area],"unrelated map changed")
        blob=b.serialize(obj,b.EVENT_CLASSES)
        need(b.loads(blob)==obj,"map Marshal roundtrip differs")
        (out/f"Map{ids[area]}.rxdata").write_bytes(blob)
    blob=b.serialize([*palette,pal])
    need(b.loads(blob)==[*palette,pal],"palette Marshal roundtrip differs")
    (out/"Tilesets.rxdata").write_bytes(blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R07_APPROVED_V3_BRIDGE_QA_OK "+json.dumps({"ids":[5112,5113],"maps":len(maps),
      "guard":True,"checked_passages":6,"sealed_mouths":2,"later_west_ports_mounted":False,
      "preview_sha256":PREVIEW,"cells_sha256":CELLS,"native":False,"published":False},sort_keys=True))
