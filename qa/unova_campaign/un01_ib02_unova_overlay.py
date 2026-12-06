"""Build the private Unova overlay on authenticated IB02 staging; no engine or saves."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from un01_qa_agent_candidate import verify_candidate
from un01_ib02_original_art import ROLES, substitute
from un01_rival_source import REVISION
from un02_bianca_mount import CONFIG, ENTRY, TILESETS, EVENT_CLASSES, FRLG_PINS, PALETTE_FILE, stage_bianca, unpack_source
from un02_bianca_first_battle import CT_PBS, TYPE, SPRITE, compile_bianca_first, compile_through_starter
from un02_cheren_first_battle import TYPE as CHEREN_TYPE, SPRITE as CHEREN_SPRITE, compile_cheren_first
from un02_mom_xtransceiver import compile_xtransceiver, audit_item_source
from un02_route2_passability import compile_route2_trial
from un02_route2_shoes_mount import stage_route2_shoes
from un03_route2_bianca_mount import stage_route2_bianca

PILOT = b"BlueLab_UnovaOpening"
HOUSE = b"BlueUnovaBiancaQA"
MAPS = set(range(4000,4007))|{4047,4078}

def palette_id(table, name):
    matches=[i for i,t in enumerate(table) if t and t.attrs.get("@tileset_name")==name]
    require(len(matches)==1,"palette name missing or duplicated: "+repr(name))
    return matches[0]

def signature(tile):
    return {k:v for k,v in tile.attrs.items() if k!="@id"}

def normalized(doors):
    return {(d["source"],d["event"],tuple(d["threshold"]),d["destination"],tuple(d["arrival"])) for d in doors}

def preserve_canal_and_add_bw1_entry(files):
    rel="Data/Map4002.rxdata"
    world=loads(files[rel])
    config=json.loads(files[CONFIG])
    route,=[d for d in config["prior_doors"] if (d["source"],d["destination"])==(4002,4004)]
    event=world.attrs["@events"][route["event"]]
    page,=event.attrs["@pages"]
    commands=page.attrs["@list"]
    require(page.attrs["@trigger"]==1 and len(commands)==6 and
            [c.attrs["@code"] for c in commands]==[111,201,411,355,412,0] and
            commands[0].attrs["@parameters"]==[12,b"BlueUnovaOpeningStory.checked_in?"] and
            commands[3].attrs["@parameters"]==[b"BlueUnovaOpeningStory.block_route"],
            "legacy Canal door contract changed")
    commands[0].attrs["@parameters"]=[12,b"BlueUnovaRoute1Entry.allowed?"]
    commands[3].attrs["@parameters"]=[b"BlueUnovaRoute1Entry.block"]
    return {**files,rel:serialize(world,EVENT_CLASSES)}


def compile_isolated(stock, scratch, archive):
    files,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
    pins=scratch/"bw1-pins"
    for rel in (CT_PBS,f"Graphics/Characters/{SPRITE}.png",f"Graphics/Trainers/{TYPE}.png",
                f"Graphics/Characters/{CHEREN_SPRITE}.png",f"Graphics/Trainers/{CHEREN_TYPE}.png"):
        p=pins/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(subprocess.check_output(["git","-C",str(stock),"show",f"{REVISION}:{rel}"]))
    audit_item_source(stock)
    files=compile_xtransceiver(compile_cheren_first(
        compile_bianca_first(compile_through_starter(files,stock),pins),pins),stock)
    files,_=compile_route2_trial(files,stock)
    return preserve_canal_and_add_bw1_entry(stage_route2_bianca(stage_route2_shoes(files)))

def build(temp, stage, receipt, projected, frlg_archive):
    require(stage==temp/"blue-mapid-ib02-stage" and stage.is_dir() and not stage.is_symlink(),
            "unexpected materialization source")
    output=temp/"blue-unova-992-overlay"
    require(not output.exists(),"overlay scratch already exists")
    report_path=stage.with_name("blue-mapid-ib02.json")
    report=json.loads(report_path.read_bytes())
    baseline={rel:(stage/rel).read_bytes() for rel in (ENTRY,TILESETS)}
    old_index=loads(baseline[ENTRY])
    require(sha256(baseline[ENTRY]).hexdigest()==receipt["index_sha256"] and
            len(old_index)==990 and not {4047,4078}&old_index.keys(),"baseline identity or ownership drift")
    with TemporaryDirectory(dir=temp,prefix="unova-992-source-") as f:
        scratch=Path(f)
        donor=scratch/"stock"
        # On this shallow Windows donor, even local-clone flags fell back to
        # packing. Initialize an independent Git directory and borrow only the
        # verified objects; there is no clone, fetch, or repack on this path.
        source=ROOT/"game"
        rev=subprocess.check_output(["git","--no-replace-objects","-C",str(source),
                                     "rev-parse","--verify","HEAD"],text=True,timeout=20).strip()
        objects=source/".git"/"objects"
        require(rev==REVISION and objects.is_dir() and objects.resolve(strict=True)==objects,
                "unexpected pinned donor object directory")
        subprocess.run(["git","-c","core.longpaths=true","init","--quiet",str(donor)],
                       check=True,timeout=25)
        git=["git","--no-replace-objects","-C",str(donor),"-c","core.longpaths=true","-c","gc.auto=0"]
        info=donor/".git"/"objects"/"info"
        info.mkdir(exist_ok=True)
        with (info/"alternates").open("x",encoding="utf-8",newline="\n") as f:
            f.write(objects.as_posix()+"\n")
        subprocess.run([*git,"cat-file","-e",f"{REVISION}^{{commit}}"],check=True,timeout=20)
        subprocess.run([*git,"checkout","--quiet","--detach",REVISION],check=True,timeout=300)
        print("UNOVA_IB02_PINNED_DONOR_READY",flush=True)
        isolated=compile_isolated(donor,scratch,frlg_archive)
    trial=loads(isolated[ENTRY])
    idx=dict(old_index)
    order=max(v.attrs["@order"] for v in idx.values())
    for inc,n in enumerate((4078,4047),1):
        entry=deepcopy(trial[n])
        entry.attrs["@order"]=order+inc
        idx[n]=entry
    index_data=serialize(idx)
    require(sha256(index_data).hexdigest()==projected["projection_sha256"],
            "compiled candidate entries do not match authenticated index projection")
    old_tiles=loads(baseline[TILESETS])
    tiles=list(old_tiles)
    candidate_tiles=loads(isolated[TILESETS])
    integrated_pilot=palette_id(tiles,PILOT)
    source_pilot=palette_id(candidate_tiles,PILOT)
    source_house=palette_id(candidate_tiles,HOUSE)
    require(signature(tiles[integrated_pilot])==signature(candidate_tiles[source_pilot]) and
            all(not t or t.attrs.get("@tileset_name")!=HOUSE for t in tiles),
            "pilot tileset changed or house already mounted")
    pilot_art="Graphics/Tilesets/BlueLab_UnovaOpening.png"
    require((stage/pilot_art).read_bytes()==isolated[pilot_art] and not (stage/PALETTE_FILE).exists(),
            "pilot art differs or house file already exists")
    house=deepcopy(candidate_tiles[source_house])
    house.attrs["@id"]=len(tiles)
    slots={source_pilot:integrated_pilot,source_house:len(tiles)}
    tiles.append(house)
    tile_data=serialize(tiles)
    require(loads(tile_data)[:-1]==old_tiles,"unrelated tileset entry changed")
    cfg=json.loads(isolated[CONFIG])
    old=report["unova_verified_door_references"]
    doors=cfg["prior_doors"]+cfg["doors"]+cfg["route2_trial_doors"]
    require(normalized(old)==normalized(cfg["prior_doors"]),"baseline door topology drift")
    evidence=verify_candidate(old_index,idx,original_doors=old,candidate_doors=doors,
                              nb_name=old_index[4002].attrs["@name"],nc_name=idx[4002].attrs["@name"])
    require(sha256(isolated[PALETTE_FILE]).hexdigest()==FRLG_PINS["Graphics/Tilesets/Interior general.png"],
            "compiled house palette does not reference the exact FRLG source")
    changed={ENTRY:index_data,TILESETS:tile_data}
    art_counts=dict.fromkeys(ROLES,0)
    for n in sorted(MAPS):
        path=f"Data/Map{n}.rxdata"
        world=loads(isolated[path])
        if n<4007:
            prior=loads((stage/path).read_bytes())
            require(prior.attrs["@tileset_id"]==integrated_pilot and
                    [prior.attrs[x] for x in ("@width","@height")]==[world.attrs[x] for x in ("@width","@height")],
                    "prior map dimensions or palette drift")
        else:
            require(not (stage/path).exists(),"new physical map already exists")
        world.attrs["@tileset_id"]=slots[world.attrs["@tileset_id"]]
        substitute(world,art_counts)
        raw=serialize(world,EVENT_CLASSES)
        require(loads(raw).attrs==world.attrs,"overlay map failed serialization: "+str(n))
        changed[path]=raw
    require(art_counts["Bianca"]==4 and art_counts["Cheren"]==2 and
            all(art_counts[r]>0 for r in ("Juniper","Mom","Father","N")),
            "missing original BW1 visual bindings: "+repr(art_counts))
    for d in doors:
        game=loads(changed[f"Data/Map{d['source']}.rxdata"])
        event=game.attrs["@events"][d["event"]]
        page=event.attrs["@pages"][0]
        jumps=[c.attrs["@parameters"] for c in page.attrs["@list"] if c.attrs["@code"]==201]
        require([event.attrs["@x"],event.attrs["@y"]]==list(d["threshold"]) and
                page.attrs["@trigger"]==1 and len(jumps)==1 and jumps[0][:4]==[0,d["destination"],*d["arrival"]],
                "candidate door no longer matches its measured pair")
    output.mkdir()
    for rel,raw in changed.items():
        p=output/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:
            f.write(raw)
        require(p.read_bytes()==raw,"private overlay write failed")
    require(all((stage/path).read_bytes()==data for path,data in baseline.items()),
            "original Index or Tilesets was overwritten")
    require(not any(output.rglob("*.png")),"map overlay unexpectedly contains graphics")
    return {**evidence,"payload_maps":sorted(MAPS),"scratch_overlay_files":len(changed),
            "house_fr_lg_graphics_in_overlay":False,
            "nuvema":4002,"untouched_baseline_tilesets":len(old_tiles),
            "compiled_pilot_palette":integrated_pilot,"private_house_palette":slots[source_house],
            "story_scripts_mounted":False,"agent_runtime_tested":False,
            "overworld_placeholders":art_counts}
