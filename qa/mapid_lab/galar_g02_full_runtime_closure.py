"""Re-seal the complete synthesized G02 runtime for embedded Windows."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path

EXTRA={
 "GalarOpeningBootHost.rb":(1,1,2,3,0,0),
 "GalarOpeningAssetWitness.rb":(1,0,3,0,0,0),
 "GalarRoute1CohortSeal.rb":(0,1,0,2,0,0),
 "GalarSoniaDexSaveGuard.rb":(1,1,2,0,1,0),
 "GalarRoute1FieldSheetBinding.rb":(1,0,0,0,0,1),
 "GalarWedgehurstChapter.rb":(1,1,1,0,1,0),
 "GalarWedgehurstPreviewBinding.rb":(0,1,0,1,0,0),
}
from galar_g02_engine_envelope_stage import RUBY_FILES
BASE={k:(*v,0,0) for k,v in RUBY_FILES.items()}
NEED={**BASE,**EXTRA}
KEYS=(b'require "digest"',b'require "json"',b"Digest::SHA256.hexdigest",b"JSON.parse",
      b"JSON.generate",b"Digest::SHA256.file(path).hexdigest")
NEW=(b"BlueGalarRailEngineEnvelope.sha256",b"BlueGalarRailEngineEnvelope.parse",
     b"BlueGalarRailEngineEnvelope.generate",b"BlueGalarRailEngineEnvelope.file_sha256(path)")
R="Runtime/"
MIRROR=R+"route1_generated_pages_receipt.json"
ROUTE=R+"opening_route1_boot_candidate.json"
OPEN=R+"opening-receipt-with-rail.json"
DATA=R+"opening-manifest-with-rail.json"
STAMP=R+"scratch-world-support-receipt.json"

def ck(x,msg):
    if not x:
        raise ValueError(msg)
def digest(raw):
    return sha256(raw).hexdigest()
def encode(o):
    return (json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()

def stage(tree,stock_path,library,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
       "fresh scratch Window tree only")
    orig=(tree/"receipt.json").read_bytes()
    report=json.loads(orig)
    ck(report["schema"]=="mapid-galar-g02-windows-rail-assembled-v1" and
       not any(report[k] for k in ("native","installer","mounted","launcher_linked")),
       "unexpected preinstalled cohort")
    files={}
    for p,h in report["files"].items():
        path=tree/p
        ck(not p.startswith("/") and ".." not in Path(p).parts and path.is_file() and
           not path.is_symlink() and path.resolve().is_relative_to(tree.resolve()),"invalid preflight asset")
        raw=path.read_bytes()
        ck(digest(raw)==h,"preflight asset bytes changed: "+p)
        files[p]=raw
    m=json.loads(files[MIRROR]); r=json.loads(files[ROUTE]); o=json.loads(files[OPEN])
    ck(digest(files[DATA])==o["manifest_candidate_sha256"]==report["nine_map_opening_sha256"] and
       digest(files[ROUTE])==o["route1_boot_candidate_sha256"] and
       digest(files[MIRROR])==r["generated_receipt_sha256"]==o["route1_generated_pages_sha256"],
       "transitive opening pins no longer round trip")
    ck(all(digest(files[R+k])==v for k,v in o["runtime_scripts"].items()) and
       all(o["runtime_scripts"][k]==v for k,v in r["scripts"].items()) and
       all(r["scripts"][k]==v for k,v in m["files"].items()),"preflight code chain drift")
    def adapt(label, raw):
        actual=tuple(raw.count(x) for x in KEYS)
        expected=NEED.get(label,(0,0,0,0,0,0))
        ck(actual==expected,"unexpected stdlib at "+label+": "+str(actual))
        res=b"".join(l for l in raw.splitlines(keepends=True) if l.strip() not in KEYS[:2])
        for a,b in zip(KEYS[2:],NEW):
            res=res.replace(a,b)
        ck(not re.search(rb"^\s*require(?:_relative)?\s",res,flags=re.M) and
           all(x not in res for x in KEYS),"unresolved embedded dependency "+label)
        return res
    rewritten={}
    for path,raw in list(files.items()):
        if not (path.startswith(R) and path.endswith(".rb")):
            continue
        name=path.removeprefix(R)
        b=adapt(name,raw)
        if raw!=b:
            rewritten[name]=[digest(raw),digest(b)]
            files[path]=b
            for idx in (m["files"],r["scripts"],o["runtime_scripts"]):
                if name in idx:
                    idx[name]=digest(b)
    ck(set(rewritten)=={k for k,v in NEED.items() if any(v)},"missing exact engine runtime dependency plan")
    files[MIRROR]=encode(m)
    r["generated_receipt_sha256"]=digest(files[MIRROR])
    files[ROUTE]=encode(r)
    o["route1_generated_pages_sha256"]=digest(files[MIRROR])
    o["route1_boot_candidate_sha256"]=digest(files[ROUTE])
    files[OPEN]=encode(o)
    lib=library.read_bytes()
    ck(b"module BlueGalarRailEngineEnvelope" in lib and b"def generate(" in lib,
       "unreviewed earlier incomplete runtime envelope")
    files[R+"GalarRailEngineEnvelope.rb"]=lib
    stock=stock_path.read_bytes()
    s=json.loads(stock)
    ck(s["stock_commit"]=="ff6091b23603b3298ad72a7584b02a51e1d01c0e" and
       [s[k] for k in ("stock_maps","transfer_commands","checked_peer_ids")]==[207,1123,[7023,7038,7099]] and
       s["mounted"] is False,"not the stock namespace audit")
    files[R+"rail-stock-audit.json"]=stock
    report["rail_hooks"]={k:digest(files[R+k]) for k in report["rail_hooks"]}
    report["files"]={k:digest(v) for k,v in sorted(files.items())}
    report["embedded_sources_translated"]=rewritten
    report["base_receipt_sha256"]=digest(orig)
    report["embedded_loading_ready_for_harness"]=True
    report["launcher_linked"]=False
    out.mkdir()
    for path,b in files.items():
        f=out/path
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b)
    (out/"receipt.json").write_bytes(encode(report))
    print(f"MAPID_GALAR_G02_FULL_EMBEDDED_CLOSURE_OK runtime={sum(x.endswith('.rb') for x in files)} native=false armed=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
