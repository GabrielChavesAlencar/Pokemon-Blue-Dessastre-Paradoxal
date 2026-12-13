"""Read only PNGs below a supplied folder; match them to signed visual source hints."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
FILE=ROOT/"docs/unova/FONTES_VISUAIS_PARA_MONTAGEM.json"
SIG=b"\x89PNG\r\n\x1a\n"

def source_catalog():
    all=json.loads(FILE.read_text(encoding="utf8"))["drawings"]
    assert len(all)==78 and len({r["slug"] for r in all})==78
    for r in all:
        geometry=json.loads((ROOT/r["geometry"]).read_text(encoding="utf8"))
        for key,expected in r["hash_candidates"].items():
            current=geometry
            tail=key
            while tail not in current:
                part,tail=tail.split(".",1)
                current=current[part]
            assert re.fullmatch("[0-9a-f]{64}",expected) and current[tail]==expected,(r["slug"],key)
    return all

def intake(root,rows):
    indexed={}
    for base,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(d for d in dirs if not (Path(base)/d).is_symlink())
        for name in sorted(files):
            p=Path(base)/name
            if p.suffix.lower()!=".png" or p.is_symlink() or not p.is_file():
                continue
            with p.open("rb") as f:
                sig=f.read(8)
                if sig!=SIG:
                    continue
                h=sha256(sig)
                for part in iter(lambda:f.read(1<<20),b""):
                    h.update(part)
            indexed.setdefault(h.hexdigest(),[]).append(str(p.relative_to(root)))
    report=[]
    for r in rows:
        matches=[{"source_field":key,"matches":indexed[digest]}
                 for key,digest in r["hash_candidates"].items() if digest in indexed]
        report.append({"recipient":r["slug"],"matches":matches,"playable_verified":False})
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,help="Exported approved artwork, checked locally and never uploaded.")
    a=p.parse_args();rows=source_catalog()
    if a.folder:
        root=a.folder.resolve(strict=True)
        if not root.is_dir():
            p.error("Expected a folder of source PNGs")
        print(json.dumps(intake(root,rows),indent=2,ensure_ascii=False))
    else:
        print(f"UNOVA_ART_INTAKE_CATALOG_OK total={len(rows)} candidates={sum(bool(x['hash_candidates']) for x in rows)}")
