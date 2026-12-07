"""Native Dive inside a two-layer Undella Bay fixture, using only its reserved MapID."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
from io import BytesIO
from struct import unpack_from, pack_into
from PIL import Image
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un11_east_white_layouts import IDS,probe as layout_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outside_source
from windows_boot import patch
from un01_ib02_original_art import Canvas

HELPER = ROOT / "qa/mapid_lab/unova_lab_native_doors.rb"


def run():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True), "hosted Unova QA only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=temp/"blue-unova-kanto-stock"
    require(game.resolve(strict=True)==game and
            subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True,timeout=20).strip()==REVISION,
            "wrong disposable engine")
    data=game/"Data"
    archive=temp/"blue-unova-un03-frlg.rar"
    packed={}
    aud=layout_source(archive,detached=packed)
    bay=loads(packed["undella_bay"])
    worlds={IDS["undella_bay"]:bay}
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    evidence,outside=outside_source(archive)
    outside=deepcopy(outside)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected Kanto outside source")
    title="BlueUnovaLeagueNeutralQA"
    outside.attrs.update({"@name":title.encode(),"@tileset_name":title.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    slot_id=len(palettes)
    roles=evidence["tiles"]
    water=roles["water_barrier"]["tile"]
    dry=roles["path"]["tile"]
    atlas=Image.open(BytesIO(blob)).convert("RGBA")
    gates=[outside.attrs[key] for key in ("@passages","@priorities","@terrain_tags")]
    extents=[unpack_from("<5I",gate.data)[4] for gate in gates]
    occupied={row["tile"] for row in roles.values()}
    unused=[t for t in range(384,min(min(extents),384+atlas.height//32*8)) if t not in occupied]
    require(len(unused)>=2 and atlas.width==256,"no spare cells in private QA palette")
    deep=unused[-1]
    x,y=((water-384)%8)*32,((water-384)//8)*32
    atlas.paste(atlas.crop((x,y,x+32,y+32)),(((deep-384)%8)*32,((deep-384)//8)*32))
    for gate,values in zip(gates,((15,15),(0,0),(7,5))):
        cells=bytearray(gate.data)
        for ident,value in zip((water,deep),values):
            pack_into("<H",cells,20+ident*2,value)
        gate.data=bytes(cells)
    out=BytesIO()
    atlas.save(out,format="PNG")
    staged[game/"Graphics"/"Tilesets"/(title+".png")]=out.getvalue()
    palettes.append(outside)
    bay.attrs["@tileset_id"]=slot_id
    table=bay.attrs["@data"]
    cells=bytearray(table.data)
    _,w,h,d,count=unpack_from("<5I",cells)
    require((w,h,d)==(43,34,3),"unexpected Undella Bay layout")
    pack_into("<H",cells,20+(16*w+31)*2,deep)
    table.data=bytes(cells)
    # Same MapID, second in-memory tile plane only when the native diving flag is set.
    depths=deepcopy(bay)
    submerged=bytearray(cells)
    fence=roles["fence_barrier"]["tile"]
    shore=roles["path"]["tile"]
    for y in range(h):
        for x in range(w):
            k=y*w+x
            channel=(15<=y<=17 and 30<=x<=37)
            pack_into("<H",submerged,20+k*2,shore)
            pack_into("<H",submerged,20+(k+w*h)*2,0 if channel else fence)
            pack_into("<H",submerged,20+(k+2*w*h)*2,0)
    depths.attrs["@data"].data=bytes(submerged)
    staged[data/"blue-unova-undella-depths.dat"]=serialize(depths,EVENT_CLASSES)
    stone=Canvas(128,128,1)
    for y in range(0,128,32):
        for x in range(0,128,32):
            stone.rect(x+7,y+8,18,21,"3d4147")
            stone.rect(x+9,y+9,14,17,"777a70")
            for line in (14,18,22):
                stone.rect(x+12,y+line,8,1,"505457")
    staged[game/"Graphics"/"Characters"/"BlueUnovaAbyssalStoneQA.png"]=stone.png()
    for mid,world in worlds.items():
        world.attrs["@tileset_id"]=slot_id
        require(not world.attrs["@events"],"neutral Sage proof contains an actor")
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA neutral sage area",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==208 and not ({4012,4014,4025,4033,4034,4040,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated annex map index")
    def to_ruby(value):
        if isinstance(value,str):
            return value.encode()
        if isinstance(value,list):
            return [to_ruby(item) for item in value]
        if isinstance(value,dict):
            return {to_ruby(key):to_ruby(item) for key,item in value.items()}
        return value
    region_rows=json.loads((ROOT/"site/public/data/regions.json").read_bytes())
    staged[data/"blue-unova-alder-neutral-annex-registry.dat"]=serialize(to_ruby(region_rows))
    staged[data/"blue-unova-alder-neutral-annex-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=temp/"blue-unova-kanto-mesa"/"x64"/name
        if src.is_file():
            staged[game/name]=src.read_bytes()
    require(game/"opengl32.dll" in staged and all(not os.path.lexists(p) for p in staged), "scratch file collision")
    helper=HELPER.read_bytes().replace(b"\r\n",b"\n")
    parts=helper.split(b"  def self.run\n")
    require(len(parts)==2,"door helper framing changed")
    changed=[]
    try:
        for target,raw in staged.items():
            with target.open("xb") as f:
                changed.append(target)
                f.write(raw)
        index.write_bytes(serialize(infos,EVENT_CLASSES))
        tiles.write_bytes(serialize(palettes))
        late=Path(__file__).with_name("un11_optional_encores_contract.rb").read_bytes()
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+late+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        cases={}
        for mode in ("BAY",):
            with TemporaryDirectory(dir=temp,prefix="blue-unova-sage-neutral-") as td:
                profile=Path(td)
                for folder in ("localappdata","appdata","saves"):
                    (profile/folder).mkdir()
                nonce=secrets.token_hex(16)
                env={key:value for key,value in os.environ.items() if not any(x in key.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
                env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                           USERPROFILE=str(profile),BLUE_MAPID_NONCE=nonce,BLUE_MAPID_PROFILE=str(profile),
                           BLUE_UNOVA_COAST_FIELD_MODE=mode,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
                with (profile/"log.txt").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
                receipt=profile/"proof.txt"
                if rc or not receipt.is_file():
                    status=profile/"error.txt"
                    raise RuntimeError(mode+": "+(status if status.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
                lines=receipt.read_text().splitlines()
                require(len(lines)==2 and lines[0]==nonce,mode+" profile receipt mismatch")
                expected="BAY|1|1|10|1|1"
                require(lines[1]==expected,mode+" unexpected native movement receipt: "+lines[1])
                file=profile/"saves"/"File A.rxdata"
                require(file.is_file() and not file.is_symlink() and
                  {f.name for f in (profile/"saves").iterdir()}<={"File A.rxdata","Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"},
                  "unsafe native Bay optional slot")
                before=sha256(file.read_bytes()).hexdigest()
                with (profile/"cold.log").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env={**env,"BLUE_UNOVA_ABYSSAL_RELOAD":"1"},
                                  stdout=log,stderr=subprocess.STDOUT,timeout=150,check=False).returncode
                cold=profile/"abyssal-cold.txt"
                if rc or not cold.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError((detail if detail.is_file() else profile/"cold.log").read_text(errors="replace")[-5500:])
                require(cold.read_text().splitlines()==[nonce,"4070|1|0"] and sha256(file.read_bytes()).hexdigest()==before,
                        "cold Bay visit did not persist")
                cases[mode]={"native_dive":1,"native_surface":1,"underwater_steps":10,"deep_tile_required":True}
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_ABYSSAL_APPROACH_NATIVE_EVENT_VISIT_COLD_OK",json.dumps({
        "engine_tested":True,"cases":cases,"temporary_maps":[4070],"new_ids":0,
        "stock_maps_unchanged":207,"optional_underwater_approach":True,"unique_native_visit":True,"cold_file_a_unchanged":True,"full_ruins_puzzle_tested":False,
        "installed":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
