"""Translate only staged G02 read/hash dependencies for embedded Ruby."""
from hashlib import sha256
import json,os,sys
from pathlib import Path

RUBY_FILES={
 "GalarOpeningLifecycleV2.rb":(0,1,0,1),
 "GalarFirstRailJourney.rb":(1,0,1,0),
 "GalarFirstRailPort.rb":(0,0,0,0),
 "GalarStationLeonHost.rb":(1,1,1,1),
 "GalarRailCohortWitness.rb":(1,1,2,1),
 "GalarRailRuntimeBinding.rb":(1,1,1,1),
 "GalarRailScratchBoot.rb":(1,1,1,1),
}

def verify(ok,why):
    if not ok:
        raise ValueError(why)

def stage(src,library,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    verify(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
           "fresh runner scratch only")
    original=library.read_bytes()
    verify(original.count(b"module BlueGalarRailEngineEnvelope")==1 and b"def sha256(raw)" in original,
           "unrecognized full envelope")
    entries={}; data={"GalarRailEngineEnvelope.rb":original}
    for name,c in RUBY_FILES.items():
        path=src/name
        verify(path.is_file() and not path.is_symlink(),"invalid staged runtime input "+name)
        raw=path.read_bytes()
        ds=b'require "digest"'; js=b'require "json"'
        d=b"Digest::SHA256.hexdigest"; j=b"JSON.parse"
        verify(tuple(raw.count(x) for x in (ds,js,d,j))==c,"runtime dependency drift "+name)
        out_bytes=b"".join(line for line in raw.splitlines(keepends=True) if line.strip() not in (ds,js))
        out_bytes=out_bytes.replace(d,b"BlueGalarRailEngineEnvelope.sha256").replace(j,b"BlueGalarRailEngineEnvelope.parse")
        verify(all(x not in out_bytes for x in (ds,js,d,j)) and
            out_bytes.count(b"BlueGalarRailEngineEnvelope.sha256")==c[2] and
            out_bytes.count(b"BlueGalarRailEngineEnvelope.parse")==c[3],"unsafe stage substitution "+name)
        verify(sha256(path.read_bytes()).digest()==sha256(raw).digest(),"staging touched repository source")
        entries[name]={"original":sha256(raw).hexdigest(),"embedded":sha256(out_bytes).hexdigest()}
        data[name]=out_bytes
    out.mkdir()
    for name,raw in data.items():
        (out/name).write_bytes(raw)
    (out/"receipt.json").write_text(json.dumps({"files":entries,"envelope":sha256(original).hexdigest(),
      "armed":False,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_EMBEDDED_RAIL_SOURCES_STAGED_OK sources=7 armed=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
