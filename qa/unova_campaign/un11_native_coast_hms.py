"""Native Surf and Waterfall proof in isolated Route 18 and Route 14 terrain variants."""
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
from un11_sage_kanto_layouts import SIX,probe as layout_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outside_source
from windows_boot import patch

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
    names=("route_14","route_18")
    require(set(names)<set(packed) and not aud["installed"],"unexpected coast sources")
    worlds={SIX[n]:loads(packed[n]) for n in names}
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
    fall,crest=unused[-2:]
    x,y=((water-384)%8)*32,((water-384)//8)*32
    pixel=atlas.crop((x,y,x+32,y+32))
    for ident in (fall,crest):
        atlas.paste(pixel,(((ident-384)%8)*32,((ident-384)//8)*32))
    for gate, values in zip(gates,((15,15,15),(0,0,0),(7,8,9))):
        cells=bytearray(gate.data)
        for ident,value in zip((water,fall,crest),values):
            pack_into("<H",cells,20+ident*2,value)
        gate.data=bytes(cells)
    buffer=BytesIO()
    atlas.save(buffer,format="PNG")
    staged[game/"Graphics"/"Tilesets"/(title+".png")]=buffer.getvalue()
    palettes.append(outside)
    # Route 14 test-only ascent off the dry central shelf. No map transfers.
    table=worlds[4059].attrs["@data"]
    cells=bytearray(table.data)
    _,w,h,d,count=unpack_from("<5I",cells)
    require((w,h,d,count)==(46,34,3,4692),"unexpected coastal dimensions")
    for yy,ident in ((13,dry),(14,crest),(15,fall),(16,fall),(17,fall),(18,fall)):
        pack_into("<H",cells,20+(yy*w+22)*2,ident)
        # The neighboring lane begins in real water so native descent starts while surfing.
        pack_into("<H",cells,20+(yy*w+23)*2,water if yy==13 else ident)
    table.data=bytes(cells)
    for mid,world in worlds.items():
        world.attrs["@tileset_id"]=slot_id
        require(not world.attrs["@events"],"neutral Sage proof contains an actor")
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA neutral sage area",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4012,4014,4025,4033,4034,4040,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        cases={}
        for mode in ("R14","R18"):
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
                require(len(lines)==2 and lines[0]==nonce and not any((profile/"saves").iterdir()),mode+" profile/save receipt")
                expected=mode+("|3|1|4|1" if mode=="R14" else "|2|0|2|1")
                require(lines[1]==expected,mode+" unexpected native movement receipt: "+lines[1])
                cases[mode]={"native_surf_boards":3 if mode=="R14" else 2,"native_waterfall_ascents":int(mode=="R14"),
                             "native_landing":True,"no_map_transfer":True}
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_ROUTE14_ROUTE18_NATIVE_SURF_WATERFALL_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4059,4063],"stock_maps_unchanged":207,
        "coastal_cases":cases,"regional_gate_fixtures_only":True,"native_hm_movement_proved":True,"sage_actors_active":False,
        "scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
