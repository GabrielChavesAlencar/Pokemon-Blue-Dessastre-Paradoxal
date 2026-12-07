"""Native round trip for the authored White BW1 eastern corridor, only a disposable fixture."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un11_sage_kanto_layouts import probe as sage_source
from un11_east_white_layouts import IDS,LOOP,probe as layout_source
from un07_opelucid_city_layout import TOWN,probe as opelucid_source
from un05_nimbasa_kanto_layout import PARK,probe as nimbasa_source
from un02_route2_passability import native_walkable,tile_path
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
    camps={}
    opelucid_source(archive,detached=camps)
    nimbasa_source(archive,detached=camps)
    sage_source(archive,detached=camps)
    packed.update(opelucid_city=camps["opelucid_city"],nimbasa_city=camps["nimbasa"],route_14=camps["route_14"])
    require(set(packed)==set(IDS) and not aud["installed"],"unexpected eastern map set")
    worlds={name:loads(raw) for name,raw in packed.items()}
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    _,outside=outside_source(archive)
    outside=deepcopy(outside)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected Kanto outside source")
    title="BlueUnovaLeagueNeutralQA"
    outside.attrs.update({"@name":title.encode(),"@tileset_name":title.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    slot_id=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(title+".png")]=blob
    neutral=[None,outside]
    def pair(name,edge):
        w=worlds[name]
        def usable(a,b):
            return all(native_walkable(w,neutral,x) for x in (a,b))
        if name in ("opelucid_city","nimbasa_city"):
            x,y=(39,18) if name=="opelucid_city" else (36,26)
            entry=(x-1,y)
            gate=(x,y)
            hub=TOWN if name=="opelucid_city" else PARK
            require(usable(gate,entry) and tile_path(w,neutral,hub,entry),
                    "existing city's authored approach cannot reach the test meeting point")
            return gate,entry
        if name=="route_14":
            gate,entry=((7,26),(8,26)) if edge=="w" else ((10,10),(10,11))
            require(usable(gate,entry),"unproved dry coast gateway")
            return gate,entry
        dx,dy={"w":(1,0),"e":(-1,0),"n":(0,1),"s":(0,-1)}[edge]
        x,y=aud["source_layouts"][name]["unmounted_landings"][edge]
        gate,entry=(x,y),(x+dx,y+dy)
        require(usable(gate,entry),"new route portal or arrival blocked")
        return gate,entry
    plan=[
        ("opelucid_city","city","route_11","w"),("route_11","e","village_bridge","w"),
        ("village_bridge","e","route_12","w"),("route_12","e","lacunosa_town","w"),
        ("lacunosa_town","e","route_13","w"),("route_13","n","undella_town","n"),
        ("undella_town","s","route_14","w"),("route_14","e","white_forest","n"),
        ("white_forest","e","route_15","w"),("route_15","e","marvelous_bridge","e"),
        ("marvelous_bridge","w","route_16","e"),("route_16","w","nimbasa_city","city"),
        ("undella_town","e","undella_bay","w")]
    require([(a,c) for a,_,c,_ in plan]==aud["white_bw1_source_graph"],"eastern graph construction drift")
    edges=[]
    def append(source,gate,dest,arrival):
        world=worlds[source]
        event=max(world.attrs["@events"],default=0)+1
        sid,did=IDS[source],IDS[dest]
        new=event_page(warp=(did,*arrival),touch=True)
        transfer=command(201,0,did,*arrival,2,0)
        transfer.attrs["@indent"]=1
        new.attrs["@list"]=[command(111,12,b"BlueUnovaEasternWalkQA.open?"),transfer,command(412),command(0)]
        world.attrs["@events"][event]=ruby("RPG::Event",id=event,name=b"UN11 QA postgame route",x=gate[0],y=gate[1],pages=[new])
        return {"source":sid,"event":event,"threshold":list(gate),"destination":did,"arrival":list(arrival)}
    for a,ea,b,eb in plan:
        ag,aa=pair(a,ea)
        bg,ba=pair(b,eb)
        edges.append([append(a,ag,b,ba),append(b,bg,a,aa)])
    triggers={(edge["source"],*edge["threshold"]) for pair in edges for edge in pair}
    require(len(triggers)==26 and all((e["destination"],*e["arrival"]) not in triggers for row in edges for e in row),
            "one-way duplicate or arrival bounce")
    for name,world in worlds.items():
        mid=IDS[name]
        world.attrs["@tileset_id"]=slot_id
        infos[mid]=ruby("RPG::MapInfo",name=name.encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==221 and not {4002,4022,4040,4045}&infos.keys(),"isolated eastern index changed")
    def native(value):
        if isinstance(value,str): return value.encode()
        if isinstance(value,list): return [native(v) for v in value]
        if isinstance(value,dict): return {native(k):native(v) for k,v in value.items()}
        return value
    staged[data/"blue-unova-eastern-edges.dat"]=serialize(native(edges))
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
        with TemporaryDirectory(dir=temp,prefix="blue-unova-east-") as td:
            profile=Path(td)
            for folder in ("appdata","localappdata","saves"):
                (profile/folder).mkdir()
            nonce=secrets.token_hex(16)
            env={key:value for key,value in os.environ.items() if not any(s in key.upper() for s in ("TOKEN","SECRET","PASSWORD"))}
            env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                       USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                       GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
            with (profile/"log.txt").open("xb") as log:
                try:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                       stdout=log,stderr=subprocess.STDOUT,timeout=830,check=False).returncode
                except subprocess.TimeoutExpired as err:
                    stage=profile/"stage.txt"
                    raise RuntimeError("eastern round trip timed out at "+(stage.read_text() if stage.is_file() else "boot")) from err
            receipt=profile/"proof.txt"
            if rc or not receipt.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-7000:])
            lines=receipt.read_text().splitlines()
            require(len(lines)==2 and lines[0]==nonce and lines[1].split("|")[:3]==["26","2","13"] and
                    int(lines[1].split("|")[-1])>200,
                    "eastern traversal receipt is not exact")
            autos={f.name for f in (profile/"saves").iterdir()}
            require(autos<={"Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"},"non-stock save in eastern route sandbox")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_WHITE_EASTERN_LOOP_AND_UNDELLA_BRANCH_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":sorted(IDS.values()),"stock_maps_unchanged":207,
        "logical_pairs":13,"native_transfers":26,"blocked_before_permission":2,"native_steps":int(lines[1].split("|")[-1]),
        "postgame_permission_fixture":True,"no_runtime_quest_or_encounter":True,"dive_active":False,
        "sandbox_autosaves":len(autos),"published":False},sort_keys=True))


if __name__=="__main__":
    run()
