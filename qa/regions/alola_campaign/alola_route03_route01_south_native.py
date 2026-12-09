"""Hosted Windows: join the physical south bridge to a gated Iki return in a disposable Kanto baseline."""
import json
import os
from pathlib import Path
import secrets
import shutil
from alola_home_native import boot, inject, require, sha, snap
from alola_outskirts_walk_native import route_and_steps
from al00_baseline import LAB, ROOT, check
import alola_route03_route01_south_source as bridge
import alola_iki_stage as iki
from server.ruby_marshal import RubyObject, loads
from stage import serialize

BASE="ALOLA_AL01BJ_STOCK_BASELINE_OK"
CASE="ALOLA_AL01BJ_NATIVE_SOUTH_BRIDGE_TO_IKI_ROUNDTRIP_OK"


def main():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-alola-campaign-unified",
            "runner/branch only; no personal data")
    read_json=lambda p:json.loads(p.read_text(encoding="utf8"))
    check(read_json(LAB/"alola_lab_candidate.json"),read_json(LAB/"extended_registry.json"))
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-south-bridge-runtime"
    profile=runner/"blue-alola-south-bridge-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-south-bridge-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
    for d in ("appdata","local","home","saves"):
        (profile/d).mkdir(parents=True)
    for renderer in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=runner/"blue-alola-home6027-mesa/x64"/renderer
        if src.is_file():
            shutil.copy2(src,game/renderer)
    require((game/"opengl32.dll").is_file(),"no checked Windows renderer")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},278",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    require(set(stock)==set(original_hash) and len(old)==385 and not ({6010,6012,6027}&set(old)),
            "an existing owner would be replaced")
    require(276 in old and not ({6010,6012,6011,6030,6000,6027,6028}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    r1ref=ROOT/"alola-layout-reference/qa/mapid_lab"
    r3ref=ROOT/"alola-south-route03-reference/qa/mapid_lab"
    source_maps,steps=bridge.prepare(r1ref,r3ref,LAB/"extended_registry.json")
    shape=bridge.read(r3ref,"alola_route03_north_layout.json")
    layers,walls,_=bridge.r3.geometry(shape)
    bridge.r3.exact(source,shape,layers,walls)
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    bridge.r3.audit_palette(game,loads((data/"Tilesets.rxdata").read_bytes()),slot,shape,layers,walls)
    r01,_=route_and_steps(game,source)
    def rebound(raw):
        m=loads(raw)
        m.attrs["@tileset_id"]=slot
        return serialize(m)
    sealed={mid:rebound(raw) for mid,raw in source_maps.items()}
    exact={6010:r01,6012:bridge.r3.map_bytes(shape,layers,slot)}
    require(all(loads(sealed[n])==loads(blob) for n,blob in exact.items()),
            "native target differs from exact-source auth and admitted tile roles")
    payloads=bridge.overlay(sealed)
    town=bridge.read(r3ref,"alola_iki_layout.json")
    require(town["id"]==6000 and town["key"]=="alola:usum:iki_town" and
            town["south"]==[14,25] and town["north"]==[14,1] and
            town["future_ports"]=={"south":"alola:usum:route_01","north":"alola:usum:mahalo_trail"},
            "Iki identity or approaches changed")
    town_layers,town_walls=iki.cells(town)
    require({(14,26),(14,0)}<=town_walls and
            not (town_walls & {(14,y) for y in range(9,26)}) and town["ceremonial_platform"]==[14,9],
            "town cap, stair or terrace changed")
    donor=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    palettes=loads((data/"Tilesets.rxdata").read_bytes())
    sheet=palettes[donor]
    art=sheet.attrs["@tileset_name"].decode("ascii")
    iki.audit_slots(sheet,(game/"Graphics/Tilesets"/(art+".png")).read_bytes(),town_layers,town_walls,town)
    payloads[6000]=bridge.school.map_bytes(town,town_layers,donor)
    rows={}
    for mid,leg in steps.items():
        origin=bridge.MERGE if mid==6012 else bridge.R1_STAND
        opposite={2:8,4:6,6:4,8:2}
        before=[origin,*(point[1:] for point in leg[:-1])]
        back=[(opposite[d],*p) for (d,_,_),p in reversed(list(zip(leg,before)))]
        rows[mid]=(leg,back)
    for mid,pair in rows.items():
        for label,route in zip(("forward","return"),pair):
            (data/f"alola-south-{mid}-{label}.csv").write_text(
                "".join(",".join(map(str,row))+"\n" for row in route),encoding="ascii")
    index=dict(old)
    issued={}
    for offset,(mid,blob) in enumerate(sorted(payloads.items()),1):
        result=data/f"Map{mid:03}.rxdata"
        with result.open("xb") as out:
            out.write(blob)
        issued[result.name.casefold()]=sha(result)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
          "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    boot(game,profile,"southbridge",f"{nonce},{CASE},16,9,32,82,4,4,2,0",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed unexpectedly after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_steps":82,"native_iki_steps":32,"caps":4,"native_warps":4,"source_refs":[6012,6010,6000],"old_maps":len(stock),
        "preserved":True,"save_files":0,"on_disk_fixture_events":2,"installed":False,"live_campaign":False,
        "school_entry_opened":False,"native_iki_entry_opened":True,"iki_live":False,
        "iki_owns_bridge_receipt":True,"iki_receipt_refusals":2,"hala_enabled":False,"kukui_replayed":False},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
