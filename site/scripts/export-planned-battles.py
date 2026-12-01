"""Pack provenance-bearing game reference rows for the public research UI.

Input: JSON array of independently verified reference encounters in each file.
No raw ROM/game files, engine code, supplied assets or unpublished saves.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from urllib.parse import urlparse

REGIONS = set("KANTO JOHTO HOENN SINNOH UNOVA KALOS ALOLA GALAR HISUI PALDEA".split())
ROLES = set("trainer gym story rival elite champion".split())

def value(o, key, default=""):
    v = o.get(key, default)
    if not isinstance(v, str):
        raise ValueError(f"{key} must be text")
    return " ".join(v.split())

def trim(row):
    while row and (row[-1] in ("", None)):
        row.pop()
    return row

def pack(paths, output):
    grouped = defaultdict(list)
    for path in paths:
        rows = json.loads(path.read_text(encoding="utf-8"))
        for ref in rows:
            region=value(ref,"region").upper()
            name=value(ref,"name")
            role=value(ref,"role")
            if region=="KALOS" and value(ref,"variant")=="Revanche do Battle Chateau":
                if name in "Viola Grant Korrina Ramos Clemont Valerie Olympia Wulfric".split():
                    role="gym"
                elif name in "Malva Siebold Wikstrom Drasna".split():
                    role="elite"
                elif name=="Diantha":
                    role="champion"
            game=value(ref,"sourceGame")
            source=value(ref,"source")
            parsed=urlparse(source)
            if region not in REGIONS or role not in ROLES or not name or not game or parsed.scheme!="https" or not parsed.hostname:
                raise ValueError(f"Invalid reference header: {region}/{role}/{name}")
            team=[]
            slots=ref["team"]
            if not isinstance(slots,list) or len(slots)>6:
                raise ValueError(f"Invalid team size: {region}/{name}")
            for slot in slots:
                species=value(slot,"species")
                level=slot["level"]
                dex=slot.get("speciesId")
                form=value(slot,"formLabel")
                orig_form=slot.get("formId",slot.get("form"))
                if not form and isinstance(orig_form,int) and orig_form>0:
                    form=f"Forma {orig_form} na edição original"
                if not species or type(level) is not int or not 1<=level<=100:
                    raise ValueError(f"Invalid team slot: {region}/{name}/{species}/{level}")
                team.append(trim([species,level,form,dex if type(dex) is int and 1<=dex<=1025 else None]))
            src=ref.get("sourceIds",ref.get("sourceId",ref.get("matchId","")))
            if isinstance(src,list):
                src=", ".join(map(str,src))
            match="Registro "+str(src) if src not in (None,"") else ""
            label=value(ref,"variant")
            area=value(ref,"area")
            if not label and match:
                label="Equipe de referência · "+match
            proof=next((ref[k] for k in ("mapSource","evidence","areaSource","sourceCapture") if isinstance(ref.get(k),str) and ref[k].startswith("https://")),"")
            grouped[region].append((game,source,trim([name,area,role,0,team,label,value(ref,"roleLabel",value(ref,"trainerClass")),value(ref,"note"),match,proof])))
    if set(grouped)!=REGIONS:
        raise ValueError(f"Missing regional exports: {sorted(REGIONS-set(grouped))}")
    output.mkdir(parents=True,exist_ok=True)
    summary={}
    for region,records in sorted(grouped.items()):
        sources=[]; known={}; seen=set(); rows=[]
        for game,source,row in records:
            if (game,source) not in known:
                known[game,source]=len(sources);sources.append([game,source])
            row[3]=known[game,source]
            serialized=json.dumps(row,ensure_ascii=False,separators=(",",":"))
            if serialized in seen:
                continue
            seen.add(serialized);rows.append(serialized)
        target=output/f"planned-battles-{region.lower()}.json"
        target.write_text(json.dumps({"schema":1,"region":region,"sources":sources},ensure_ascii=False,separators=(",",":"))[:-1]+
                          ',"rows":['+',\n'.join(rows)+']}\n',encoding="utf-8")
        decoded=[json.loads(row) for row in rows]
        summary[region]={"records":len(rows),"with_team":sum(bool(r[4]) for r in decoded),
                         "roles":dict(Counter(r[2] for r in decoded)),"bytes":target.stat().st_size}
    return summary

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",nargs="+",type=Path)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    print(json.dumps(pack(args.inputs,args.out),ensure_ascii=False,indent=2))
