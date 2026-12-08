"""Walk the composed Verdant Cavern only in a disposable Windows Actions copy."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil

from alola_verdant_compose import compose
from alola_home_native import boot, inject, path, require, sha, snap
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01AW_NATIVE_VERDANT_WALK_OK"
BASE="ALOLA_AL01AW_STOCK_BASELINE_OK"
SOURCE_SHA="a97117d682894e5bb4ee85050fff72f69a4c485fa67181ee0ce41c873d043219"


def cavern_and_steps(game, source, *, segmented=False):
    reference = ROOT/"alola-verdant-geometry/qa/mapid_lab"
    report,cells,dry,sequence,join,source_map = compose(reference,source,native_payload=True)
    require(report["sha256"]==SOURCE_SHA and report["size"]==[44,58] and
            report["itinerary_steps"]==168 and join=={(24,25),(24,26)},
            "Verdant composition differs from the approved source")
    data=game/"Data"
    palettes=loads((data/"Tilesets.rxdata").read_bytes())
    slots=[]
    for index, obj in enumerate(palettes):
        if not obj:
            continue
        palette=obj.attrs
        raw_name=palette["@tileset_name"]
        basename=raw_name.decode("utf8") if isinstance(raw_name,bytes) else str(raw_name)
        if basename != "Caves" and not basename.endswith("_Caves"):
            continue
        atlas=game/"Graphics/Tilesets"/(basename+".png")
        if (atlas.is_file() and sha(atlas)==source_map.ATLAS_SHA and
                all(sha256(palette[tag].data).hexdigest()==want for tag,want in source_map.TABLE_SHA.items())):
            slots.append(index)
    require(len(slots)==1,"authentic Caves palette missing or ambiguous in staged Kanto")
    blob=source_map.map_bytes(*report["size"],cells,slots[0])
    row=[]
    blockers={0:2,2:8,6:8}  # sealed R02 mouth, first den face, Totem pedestal
    dirs={2:(0,1),8:(0,-1)}
    for idx,(origin,destination) in enumerate(zip(sequence,sequence[1:])):
        if idx in blockers:
            direction=blockers[idx]
            dx,dy=dirs[direction]
            require((origin[0]+dx,origin[1]+dy) not in dry,"negative probe points at dry floor")
            row.append((0,direction,*origin))
        row.extend(path(origin,destination,dry))
    require(sum(r[0] for r in row)==168 and len(row)==171 and
            sequence[0]==sequence[-1]==(22,56),"native itinerary differs from source")
    if segmented:
        return blob, sequence, [path(a,b,dry) for a,b in zip(sequence,sequence[1:])]
    return blob,row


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
    game=runner/"blue-alola-verdant-walk-runtime"
    profile=runner/"blue-alola-verdant-walk-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-verdant-walk-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
    require(snap(data)==original_hash,"initial scratch copy differs from pinned harness")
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
    # Game.start_new may normalize maps in the scratch copy before we mount
    # Verdant. Inventory must remain identical, then bytes must stay fixed.
    require(set(stock)==set(original_hash),"stock boot changed the map inventory")
    require(len(old)==385 and not ({6011,6012,6032}&set(old)),
            "stock MapInfos changed inventory size or claimed an Alola ID")
    boot_changed=sorted(name for name in stock if stock[name]!=original_hash[name])
    print("ALOLA_AL01AW_STOCK_BOOT_MAP_REWRITES",json.dumps(boot_changed))
    require(276 in old and not ({6011,6012,6032}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    blob,rows=cavern_and_steps(game,source)
    (data/"alola-verdant-walk.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
    walked=sum(row[0] for row in rows)
    blocked=len(rows)-walked
    require(blocked==3,"negative coverage changed")
    index=dict(old)
    mid=6032
    result=data/"Map6032.rxdata"
    with result.open("xb") as out:
        out.write(blob)
    issued={result.name.casefold():sha(result)}
    index[mid]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] 6032 Verdant",
      "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+1,
      "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    boot(game,profile,"verdant_walk",f"{nonce},{CASE},6032,{walked},3,0",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"map_id":mid,"native_steps":walked,
        "internal_seam_crossings":2,"sealed_exterior":True,"trial_events":0,"blocked_probes":blocked,"old_maps":len(stock),
        "save_files":0,"native_warps":0,"stock_boot_map_rewrites":boot_changed,
        "baseline_preserved_after_mount":True,"installed":False},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
