"""Stage the BW1 Route 1 group without changing the historical Canal assignment or gates."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map

FILE = "Data/Map4004.rxdata"
ART = {
    "NPC_B1W1_Bianca": ((4,17),"340f5154d02c6d18928cad5a7e1fa38596579805b6d506a01d8fe378d50e90c7"),
    "NPC_B1W1_Cheren": ((6,17),"f588045e1769b7f5eb796441e25620a8a41439f5e73bf24eb191f4841da813f2"),
}
CUE = (5,18)
EVENT_KEY = "UNOVA_U07_ROUTE1_GROUP"

def compile_group(files,stock):
    doc=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    events={e["key"]:e for e in doc["events"]}
    require(events[EVENT_KEY]["requires"]==["UNOVA_U07_MOM_TOWN_MAP"] and
            not events[EVENT_KEY]["grants_once"] and not events[EVENT_KEY]["installed"],"Route 1 group contract changed")
    require(events["UNOVA_U07_JUNIPER_CAPTURE_TUTORIAL"]["requires"]==[EVENT_KEY],
            "capture tutorial must remain downstream")
    config=json.loads(files[CONFIG])
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    cells={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
    landings={tuple(d["arrival"]) for d in config["prior_doors"] if d["destination"]==4004}
    newspots={p for p,_ in ART.values()}|{CUE}
    require(len(cells)==3 and len(newspots)==3 and not (newspots&(cells|landings)),"group overlaps doors or Canal")
    tiles=loads(files["Data/Tilesets.rxdata"])
    compiled=world.attrs["@events"]
    method="BlueUnovaRouteGroup.play"
    for art,(p,pin) in ART.items():
        asset=(stock/f"Graphics/Characters/{art}.png").read_bytes()
        require(sha256(asset).hexdigest()==pin,"unpinned BW1 art: "+art)
        passable_point(world,tiles,*p)
        page=event_page(script=method,sprite=art)
        page.attrs["@list"]=[command(0)]
        i=max(compiled)+1
        compiled[i]=ruby("RPG::Event",id=i,x=p[0],y=p[1],name=art.encode("ascii"),pages=[page])
    passable_point(world,tiles,*CUE)
    page=event_page(script=method)
    page.attrs.update({"@trigger":1,"@through":True})
    cue_id=max(compiled)+1
    compiled[cue_id]=ruby("RPG::Event",id=cue_id,x=CUE[0],y=CUE[1],
                           name=b"Encontro do grupo BW1 QA",pages=[page])
    raw=serialize(world,EVENT_CLASSES)
    reread=loads(raw).attrs["@events"]
    require(len(reread)==6 and all(reread[k]==v for k,v in original.items()) and
            reread[cue_id].attrs["@pages"][0].attrs["@trigger"]==1,"Canal or doors drifted")
    return {**files,FILE:raw}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-route1-group-") as folder:
        scratch=Path(folder)
        files,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        prior=compile_town_map(compile_lab(compile_events(files,stock),stock),stock)
        new=compile_group(prior,stock)
        require({p for p in prior if prior[p]!=new[p]}=={FILE}, "Route 1 group changed other maps")
    print("UNOVA_UN02_ROUTE1_GROUP_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4004,"new_events":3,"cue":CUE,"existing_route_events_preserved":3,
                      "canal_changed":False,"native_tested":False,"can_install":False},sort_keys=True))
