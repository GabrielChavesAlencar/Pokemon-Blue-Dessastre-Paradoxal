"""Find pinned BW1 Dreamyard battle evidence without copying or executing donor JavaScript."""
from hashlib import sha256
import json
from pathlib import Path
import os
import re
import subprocess
import sys

from source_inventory import ROOT, require, source_json

PINS={
    "a":"https://raw.githubusercontent.com/Scotts-Thoughts/pokemon-data/96107bb60fc031b699602483ce67fe201443af1d/trainers/black_white.js",
    "b":"https://raw.githubusercontent.com/JonatanUHC/PokeFeur/012259145f9f29fb33d64ecc218dff1c966bb1fd/bw_vanilla_data.js",
}
CAP=20_000_000
ZONE=re.compile(r"dream[\s_-]*yard|vestiges?\s+du\s+r[eê]ve|dream\s+ruins",re.I)
PLASMA=re.compile(r"\b(?:team\s+)?plasma\b",re.I)
SPECIES=re.compile(r"\b(?:patrat|purrloin|munna)\b",re.I)
BW2=re.compile(r"black\s*2|white\s*2|\bB2W2\b",re.I)


def probe(raw):
    source=raw.decode("utf-8-sig")
    lines=source.splitlines()
    anchors=[]
    for i,line in enumerate(lines):
        if not ZONE.search(line):
            continue
        # Bounds prevent grouping an unrelated trainer merely because
        # their appearance is near a map name in a long export.
        near="\n".join(lines[max(0,i-4):i+5])
        anchors.append({"line":i+1,"plasma_within_4_lines":bool(PLASMA.search(near)),
                        "species_in_context":sorted({m.group().upper() for m in SPECIES.finditer(near)}),
                        "context_mentions_bw2":bool(BW2.search(near))})
    pairs=[]
    for i,line in enumerate(lines):
        if PLASMA.search(line):
            near="\n".join(lines[max(0,i-2):i+3])
            species=sorted({m.group().upper() for m in SPECIES.finditer(near)})
            if species:
                pairs.append({"line":i+1,"species":species,"area_named":bool(ZONE.search(near))})
    return {"sha256":sha256(raw).hexdigest(),"bytes":len(raw),"lines":len(lines),
            "area_anchors":anchors[:30],"plasma_species_candidates":pairs[:40],
            "area_anchor_count":len(anchors),"plasma_species_candidate_count":len(pairs)}


def main():
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","Unova hosted QA only")
    existing=source_json((ROOT/"qa/unova_campaign/un03_bw1_exact_moves.json").read_bytes())
    for tag,url in PINS.items():
        old=existing["source_"+tag]
        require(old.replace("https://github.com/","https://raw.githubusercontent.com/").replace("/blob/","/")==url,
                "source differs from the recorded BW1 provenance")
    # Verify the text scanner distinguishes an explicit location from a generic grunt.
    x=probe(b'Dreamyard\n  Team Plasma: Patrat\nMunna')
    y=probe(b'Team Plasma: Patrat\nPurrloin')
    require(x["area_anchor_count"]==1 and x["plasma_species_candidates"][0]["area_named"] and
            y["area_anchor_count"]==0 and not y["plasma_species_candidates"][0]["area_named"],
            "area inference boundaries drifted")
    receipt={}
    for tag,url in PINS.items():
        raw=subprocess.check_output(["curl","-fLsS","--proto","=https","--proto-redir","=https",
                                     "--max-time","45","--max-filesize",str(CAP),url],timeout=55)
        require(1000<=len(raw)<=CAP, f"source {tag} size is outside expected limits")
        receipt[tag]=probe(raw)
    print("UNOVA_UN03_BW1_DREAMYARD_PLASMA_CANDIDATE_AUDIT_ONLY",json.dumps({
        "sources":receipt,"battle_order_verified":False,"exact_teams_verified":False,
        "requires_source_review":True,"game_files_emitted":0,"published":False},sort_keys=True))


if __name__=="__main__":
    main()
