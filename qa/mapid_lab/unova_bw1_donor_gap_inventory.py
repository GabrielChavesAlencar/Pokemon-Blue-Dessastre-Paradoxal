"""Read the exact first-party donor objects; never stage or redistribute them."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
AUTHOR="2bc0738373347c90df48e13481d2ef05a7dc2d12"
DONOR="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BRANCH="refs/heads/qa/mapid-unova-route2-bw1-source"
TYPE="UNOVAIAN_B1W1_BIANCA"
SPRITE="Graphics/Characters/NPC_B1W1_Bianca.png"
PORTRAIT="Graphics/Trainers/UNOVAIAN_B1W1_BIANCA.png"
DEFS=re.compile(r"(?im)^\s*\[XTRANSCEIVER\]\s*$|(?:\bid\s*:|:id\s*=>)\s*:XTRANSCEIVER\b")
NAMES=re.compile(r"x\s*transceiver",re.I)


def need(ok,why):
    if not ok:
        raise ValueError(why)


def raw_git(directory,*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(directory),*args],timeout=40)


def text(p):
    return p.read_text(encoding="utf-8-sig")


def read_only(audit_folder,author):
    sys.path.insert(0,str(author/"qa/unova_campaign"))
    import source_inventory as inventory
    import un01_rival_source as rivals
    need(Path(rivals.__file__).resolve().parent==author/"qa/unova_campaign" and rivals.REVISION==DONOR,
         "wrong authored donor inventory")
    def obj(relative):
        return raw_git(audit_folder,"cat-file","blob",DONOR+":"+relative)
    source={key: rivals.pinned(key,obj(key)) for key in (SPRITE,PORTRAIT,rivals.BASE_PBS,rivals.CT_PBS,rivals.CREDITS)}
    sheet=rivals.png_dimensions(source[SPRITE],(256,256))
    portrait=rivals.png_dimensions(source[PORTRAIT],(160,160))
    base,ct=(rivals.trainer_sections(source[key]) for key in (rivals.BASE_PBS,rivals.CT_PBS))
    need(TYPE not in base and ct[TYPE]=={"Name":"Unovaian Pokemon Trainer","Gender":"Female"},
         "source trainer type is not the exact named female BW1 type")
    credits=source[rivals.CREDITS]
    need(b"Gen 5 Characters in Gen 4 OW style by DiegoWT" in credits and
         b"BW VS rips came from Barubary" in credits,"upstream credits differ")

    pbs=raw_git(audit_folder,"ls-tree","-rz","--name-only",DONOR,"PBS").decode("utf8").split("\0")
    item_paths=[name for name in pbs if re.fullmatch(r"PBS/(?:.*/)?items[^/]*\.txt",name)]
    need(len(item_paths)>=2 and "PBS/items.txt" in item_paths,"incomplete source item inventory")
    for name in item_paths:
        row=obj(name).decode("utf-8-sig")
        need(not NAMES.search(row) and not DEFS.search(row),"approved donor already defines Xtransceiver; audit exact entry separately")
    item_raw=obj("Data/items.dat")
    need(inventory.git_blob(item_raw)=="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
         "compiled donor item catalog changed")
    items=inventory.loads(item_raw)
    need(type(items) is dict and "TOWNMAP" in items and
         all(str(key).upper()!="XTRANSCEIVER" for key in items),
         "compiled donor contains Xtransceiver or does not match native catalog shape")
    files=raw_git(ROOT,"ls-files","-z","scripts","data").decode("utf8").split("\0")
    definitions=[]
    for name in filter(None,files):
        p=ROOT/name
        if p.suffix.lower() not in (".rb",".txt",".pbs",".py",".yml",".yaml",".json"):
            continue
        if DEFS.search(p.read_text(encoding="utf-8-sig",errors="replace")):
            definitions.append(name)
    need(not definitions,"active project definition found; review instead of assuming absent")
    return {
        "bianca":{"overworld":list(sheet),"portrait":list(portrait),"trainer_type":TYPE,
                  "trainer_registry":rivals.CT_PBS,"source_credits_verified":True,
                  "source_files":{key:{"git_blob":inventory.git_blob(source[key]),
                      "sha256":sha256(source[key]).hexdigest()} for key in (SPRITE,PORTRAIT,rivals.CT_PBS)},
                  "source_identity_verified":True,"deployed_compiled_type_or_art_verified":False},
        "xtransceiver":{"donor_pbs_item_tables_scanned":len(item_paths),"compiled_donor_item_records":len(items),
                        "donor_runtime_item_present":False,"active_project_item_definitions":definitions,
                        "compiled_catalog_git_blob":inventory.git_blob(item_raw)}
    }


def verify_contract(author):
    plan=json.loads((author/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    rows={r["key"].removeprefix("UNOVA_U07_"):r for r in plan["events"]}
    order=["STARTER_GIFT","BIANCA_FIRST_BATTLE","CHEREN_FIRST_BATTLE","MOM_XTRANSCEIVER","VISIT_BIANCA_HOME"]
    for j,key in enumerate(order):
        row=rows[key]
        need(not row["installed"] and row["map_id"] is None and row["event_id"] is None and
             row["requires"]==(["UNOVA_U07_"+order[j-1]] if j else []),
             "the exact authored chain does not match the detached donor plan")
    need(rows["BIANCA_FIRST_BATTLE"]["battle_policy"]==rows["CHEREN_FIRST_BATTLE"]["battle_policy"]=="ADVANCE_ON_LOSS" and
         rows["MOM_XTRANSCEIVER"]["grants_once"]==[{"category":"KEY_ITEM","token":"XTRANSCEIVER","amount":1}],
         "chapter rules or item count changed")
    a=author/"qa/unova_campaign"
    cheren=text(a/"un02_cheren_first_battle.py")
    mother=text(a/"un02_mom_xtransceiver.py")
    code=text(a/"un02_mom_xtransceiver.rb")
    rival=text(a/"un03_route2_bianca.rb")
    sheet=text(a/"un02_bianca_first_battle.py")
    need('ACTOR=(12,5)' in cheren and 'APPROACH=(12,6)' in cheren and
         'event_page(script="BlueUnovaFirstCheren.play"' in cheren and
         '$game_map.map_id==4001' in code and 'APPROACH = [11,8].freeze' in code and
         'state[BlueUnovaFirstCheren::DONE]==true' in code and
         'ACTOR=(11,7)' in mother and 'event_page(sprite=ART,script="BlueUnovaMomXtransceiver.play")' in mother and
         'GameData::Item.register(' in code and 'qa/mapid-unova-campaign-unified' in code and
         'BlueUnovaRoute2Bianca' in rival and 'TYPE = :'+TYPE in rival and
         'NPC_B1W1_Bianca' in sheet, "author coordinates, source guard or type differ")
    trial=text(ROOT/"qa/mapid_lab/unova_windows_native_trial.py")
    installed=text(ROOT/"scripts/mapid_windows/acquire_inputs.py")
    need(DONOR in installed and 'exact_checkout(git,game,DECADES_REV)' in installed and
         all(token not in trial for token in ("BlueUnovaMomXtransceiver","XTRANSCEIVER","BlueUnovaRoute2Bianca")),
         "deployed QA may now bind a previously blocked event; investigate")
    return {"sequence":order,"bedroom_cheren":{"reference_map":4000,"actor":[12,5],"approach":[12,6]},
            "mother":{"reference_map":4001,"actor":[11,7],"approach":[11,8],"native_bound":False},
            "author_item_registration":"SCRATCH_ONLY_NOT_APPROVED_INTEGRATED",
            "precise_blocker":"No native Xtransceiver item/PBS entry in the pinned donor or active overlays; the two bedroom rival receipts and physical event of mom are not mounted in 993. A flag cannot replace one authenticated key item."}


if __name__=="__main__":
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.name=="posix","Linux source-only inventory")
    author=(ROOT/"_unova-author").resolve(strict=True)
    where=Path(sys.argv[1]).resolve(strict=True)
    need(where==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-pinned-inventory.git" and
         raw_git(where,"rev-parse","--verify","FETCH_HEAD").decode().strip()==DONOR and
         author.parent==ROOT and raw_git(author,"rev-parse","--verify","HEAD").decode().strip()==AUTHOR,
         "unexpected isolated donor or author checkout")
    findings=read_only(where,author)
    findings["xtransceiver"].update(verify_contract(author))
    findings.update(native_tested=False,rights_inferred=False,item_or_flags_granted=False,assets_redistributed=0)
    print("UNOVA_BW1_PINNED_DONOR_AND_DEPLOYMENT_GAPS",json.dumps(findings,sort_keys=True))
