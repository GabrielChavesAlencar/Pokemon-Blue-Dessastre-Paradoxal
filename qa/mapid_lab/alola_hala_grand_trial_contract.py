"""Reference-only Hala QA. No bound actor, battle, reward or region gate."""
import argparse
from hashlib import sha1
from io import BytesIO
import json
from urllib.request import urlopen

from alola_iki_stage import HERE,need
from registry import parse,validate

EXPECTED=("verdant_trial","nebby_return","iki_return")
TEAM=(("MACHOP",15,None),("MAKUHITA",15,None),("CRABRAWLER",16,"FIGHTINIUMZ"))
MILESTONES=("FIGHTINIUMZ","TAUROS_CHARGE")
ACTOR={"label":"KANTO_FRLG_GENTLEMAN_FALLBACK","name":"NPC_FRLG_Gentleman","bind":False,"is_original_hala":False,"pin":"ff6091b23603b3298ad72a7584b02a51e1d01c0e","git_blob":"589032fc7fe0f664b5bd376162591afb16b71795"}


def check(p):
    need(set(p)=={"schema","edition","region","venue_reference","role","expected_receipts","team",
         "source_victory_milestones","walking_candidate","awards_live","region_linked"} and
         (p["schema"],p["edition"],p["region"],p["venue_reference"],p["role"])==
         (1,"USUM","alola",6000,"first_melemele_grand_trial"),"unexpected USUM role or venue")
    need(p["walking_candidate"]==ACTOR and p["walking_candidate"]["bind"] is False and
         p["walking_candidate"]["is_original_hala"] is False,"fallback is neither Hala nor active")
    need(tuple(p["expected_receipts"])==EXPECTED and tuple(tuple(x) for x in p["team"])==TEAM and
         tuple(p["source_victory_milestones"])==MILESTONES,"original USUM team, order or wins drifted")
    need(p["awards_live"] is False and p["region_linked"] is False,"nothing activates in this proof")
    return p


def load_plan():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    need(validate(reg).get(6000)=="alola:usum:iki_town","existing Iki owner differs")
    return check(json.loads((HERE/"alola_hala_grand_trial_contract.json").read_text(encoding="utf8")))


def preview(p,local_owned,receipts,outcome):
    check(p)
    if local_owned is not True or receipts!=EXPECTED:
        return "withheld"
    if outcome=="win":
        return "source_post_victory_milestones"
    return "no_source_win_credit"


def identify_stock_candidate():
    from PIL import Image
    url=("https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/"+ACTOR["pin"]+
         "/Graphics/Characters/"+ACTOR["name"]+".png")
    with urlopen(url,timeout=20) as reply:
        data=reply.read(50_001)
    need(0<len(data)<=50_000,"unexpected stock image size")
    git_blob=sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
    need(git_blob==ACTOR["git_blob"],"wrong named asset or checksum")
    with Image.open(BytesIO(data)) as src:
        need(src.format=="PNG" and src.size==(256,256),"stock charset is not the expected grid")
        rgba=src.convert("RGBA")
        frame_counts=[]
        for y in range(4):
            frame_row=[rgba.crop((x*64,y*64,(x+1)*64,(y+1)*64)) for x in range(4)]
            need(all(im.getchannel("A").getbbox() is not None for im in frame_row),
                 "blank cell in stock Kanto gear")
            count=len({im.tobytes() for im in frame_row})
            need(count>=2,"row has no walking frame variation")
            frame_counts.append(count)
    return {"stock_blob":git_blob,"label":ACTOR["label"],"png_size":[256,256],
            "nonempty_frames":16,"distinct_frames_per_row":frame_counts,
            "looking_and_walking_in_engine":False,"binding_performed":False,"art_copied":False,
            "original_hala":False}


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--stock",action="store_true")
    x=a.parse_args()
    p=load_plan()
    print("MAPID_ALOLA_AL01AE_HALA_USUM_CONTRACT_OK",json.dumps(
          {"roster_slots":len(p["team"]),"battle_live":False,"starter_or_save_touched":False},sort_keys=True))
    if x.stock:
        print("MAPID_ALOLA_AL01AE_KANTO_WALK_FALLBACK_STATIC_OK",json.dumps(identify_stock_candidate(),sort_keys=True))
