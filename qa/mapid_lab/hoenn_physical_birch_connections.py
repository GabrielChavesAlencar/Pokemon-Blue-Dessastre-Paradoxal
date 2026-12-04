"""Source-authenticated, additive Hoenn opening seam for a future isolated build."""
from dataclasses import dataclass
from hashlib import sha1
import json
import re

from hoenn_lab_inventory import REV, ROOT
from hoenn_lab_package import supplementary
from hoenn_physical_birch_source import authored_scope, need, physical_layout, sha

SOURCE=(7,"N",0,101,"S",0)
INSTALLED=(2000,"N",0,2001,"S",0)
FILE="PBS/map_connections.txt"
WIRE=b"2000,North,0,2001,South,0"
SIDES={v.upper():k for k,v in {"N":"North","S":"South","E":"East","W":"West"}.items()}
SIDES.update({k:k for k in tuple(SIDES.values())})
NUM=re.compile(r"[+-]?[0-9]{1,7}\Z")
MAP=re.compile(r"[0-9]{1,7}\Z")
DELIVERED="fd2fdfdfe2f2aa3585a569bfd19d88880a2c65d9"


@dataclass(frozen=True)
class Seam:
    source_blob:str
    source_sha256:str
    ranges:tuple[tuple[int,int,int],...]


def parsed(raw):
    need(type(raw) is bytes and len(raw)<=1_000_000,"expected bounded PBS bytes")
    rows=[]
    for num,ln in enumerate(raw.decode("utf-8-sig").splitlines(),1):
        line=ln.split("#",1)[0].strip()
        if not line:
            continue
        parts=[v.strip() for v in line.split(",")]
        need(len(parts)==6,f"unrecognized connection at line {num}")
        a,d,x,b,e,y=parts
        need(MAP.fullmatch(a) and MAP.fullmatch(b) and NUM.fullmatch(x) and NUM.fullmatch(y),
             f"invalid connection ID/offset at line {num}")
        d,e=d.upper(),e.upper()
        if d in SIDES and e in SIDES:
            left,right=SIDES[d],SIDES[e]
        else:
            need(NUM.fullmatch(d) and NUM.fullmatch(e),f"unsupported mixed connection directions at line {num}")
            left,right=int(d),int(e)
        rows.append((int(a),left,int(x),int(b),right,int(y)))
    return rows


def normalize(row):
    return min(row,row[3:]+row[:3],key=lambda x:x[0])


def source_seam():
    maps,tiles,ledger=authored_scope()
    raw=supplementary(FILE,ledger)
    need([r for r in parsed(raw) if {r[0],r[3]}=={7,101}]==[SOURCE],
         "expected exactly the pinned original Littleroot↔Route 101 row")
    layout=physical_layout(maps,tiles)
    need(layout["source_border_cells"]["south"]==[
        [[2000,10,0],[2001,10,19]],[[2000,11,0],[2001,11,19]]],
        "no proven south doorway for the authored seam")
    start=layout["rescue_points"]
    need(start==[(10,18),(11,18)],"authored seam no longer leads immediately to the Birch touch cells")
    return Seam(ledger[FILE]["sha"],sha(raw),((2000,10,0),(2000,11,0),(2001,10,19),(2001,11,19)))


def collision(row):
    a,d,_,b,e,_=row
    if {a,b}=={2000,2001}:
        return True
    # Explicit x/y legacy notation cannot be safely classified to a face here.
    for map_id,side,wanted in ((a,d,{2000:"N",2001:"S"}),(b,e,{2000:"N",2001:"S"})):
        if map_id in wanted and (not isinstance(side,str) or side==wanted[map_id]):
            return True
    return False


def export_with_verified_seam(current:bytes, *, other_active_pbs=()):
    """Return additive bytes; callers must provide all sibling inputs active in their compiler."""
    seam=source_seam()
    return _add(current,other_active_pbs,seam)


def _add(current,others,seam):
    need(isinstance(seam,Seam),"source seam was not authenticated")
    need(isinstance(others,(tuple,list)) and len(others)<=64,"expected finite sibling PBS inputs")
    groups=[current,*others]
    need(all(type(g) is bytes for g in groups),"invalid connection input bytes")
    native=parsed(current)
    siblings=[r for g in others for r in parsed(g)]
    rows=native+siblings
    exact=normalize(INSTALLED)
    exact_count=sum(normalize(r)==exact for r in rows)
    need(exact_count<=1,"existing Littleroot↔Route 101 seam is duplicated")
    need(not any(normalize(r)!=exact and collision(r) for r in rows),"another connection owns a Hoenn opening face")
    if exact_count:
        return current
    # Never rewrite comments or newline/order conventions of any prior connection.
    newline=b"\r\n" if b"\r\n" in current else b"\n"
    join=newline if current and current!=b"\xef\xbb\xbf" and not current.endswith(b"\n") else b""
    result=current+join+WIRE+newline
    need(result.startswith(current) and parsed(result)==native+[INSTALLED],
         "append does not preserve existing parsed connections")
    return result


def delivered_source_controls():
    """Confirm the exact delivered source chain, not any arbitrary edited local installation."""
    blobs={
        "scripts/mapid_windows/runtime_prepare.py":"abd8939fbf3f28f9817d12f622db971a78d33857",
        "scripts/mapid_windows/CompileGeography.rb":"7735f93253e1eb3395ae3c12fdb3ea90d97b48fb",
        "qa/mapid_lab/decades_9000_pbs.py":"a5155344730172cc2c9984d49e321d3fc6da4e16",
        "qa/mapid_lab/integrated_gate_a_native.py":"a398fdc19912e20ab3196dc5d771c92f1522f688",
    }
    raw={p:(ROOT/p).read_bytes() for p in blobs}
    need(all(sha1(f"blob {len(v)}\0".encode()+v).hexdigest()==blobs[p] for p,v in raw.items()),
         "checkout no longer matches the delivered source blobs")
    src,geo,pbs,stage=(v.decode("utf-8") for v in raw.values())
    need('stage_hoenn(game,tmp,witness=False,start_metadata=True)' in src and
         'BlueMapIDCompileGeography.compile_hoenn("Data/blue-mapid-ib04-hoenn-metadata.txt")' in src and
         'BlueMapIDCompileGeography.compile_hoenn_start("Data/blue-mapid-hoenn-start-metadata.txt")' in src and
         'BlueMapIDCompileGeography.compile_johto("Data/blue-mapid-ia02-johto-connections.txt")' in src,
         "the delivered windows compiler stage changed")
    need(geo.count("Compiler.send(:compile_connections,src)")==1 and
         "combined native graph mismatch" in geo and
         'compiled.fetch(2002).dive_map_id==2003' in geo and
         'def self.compile_hoenn_start' in geo and "compile_hoenn_connections" not in geo,
         "different delivered compiler ownership")
    need('connection_lines, _ = open_pbs(folder, "map_connections.txt")' in pbs and
         'need(not any(l.strip() and not l.lstrip().startswith("#") for l in connection_lines),' in pbs and
         'unattested active base PBS map connections' in pbs and 'collect("map_connections.txt"' not in pbs,
         "base connection absence check no longer proven")
    extract=stage.split("def stage_hoenn(game",1)[1].split("U_MARKER",1)[0]
    need("map_connections" not in extract and "DiveMap = 2003" in extract,"stage Hoenn no longer limited to metadata")
    return {p:sha(v) for p,v in raw.items()}


def test():
    seam=source_seam()
    base=b"\xef\xbb\xbf# unchanged\r\n347,E,0,348,W,0\r\n1001,North,0,1000,South,0\r\n2001,N,0,2006,S,0"
    added=_add(base,(),seam)
    need(added==base+b"\r\n"+WIRE+b"\r\n","mixed graph bytes changed")
    need(_add(added,(),seam)==added and _add(base,(b"2001,South,0,2000,North,0\n",),seam)==base and
         _add(b"\xef\xbb\xbf",(),seam)==b"\xef\xbb\xbf"+WIRE+b"\n","idempotency/BOM failed")
    rows=(b"2000,North,1,2001,South,0",b"2000,North,0,2008,South,0",
          b"2008,North,0,2001,South,0",b"2000,10,0,2008,10,1",
          b"2001,S,0,2000,N,0\n"+WIRE,b"2000,invalid,0,2001,South,0")
    for hostile in rows:
        try:
            _add(base,(hostile,),seam)
        except ValueError:
            continue
        raise ValueError("conflicting connection was not rejected")
    print(json.dumps(dict(marker="MAPID_HOENN_AUTHORED_LITTLEROOT_ROUTE101_SEAM_ADDITIVE_ONLY",
        delivered_commit=DELIVERED,delivered_base_pbs_has_active_rows=False,
        delivered_hoenn_compiler_only_map_metadata=True,delivered_proof_run=47405898320,
        delivered_source_controls=delivered_source_controls(),
        source_revision=REV,source_blob=seam.source_blob,source_sha256=seam.source_sha256,
        source=SOURCE,target=INSTALLED,approaches=seam.ranges,negative_cases=len(rows),
        installed=False,pbs_written=False,native=False),sort_keys=True))


if __name__=="__main__":
    test()
