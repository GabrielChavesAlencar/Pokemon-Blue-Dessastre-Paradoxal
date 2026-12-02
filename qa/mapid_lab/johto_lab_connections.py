"""JR06a: preserve all exact author edge orientations and offsets in the extended namespace."""
import json
from pathlib import Path
import sys

QA = Path(__file__).resolve().parent
sys.path.insert(0,str(QA.parents[1]))
from qa.unified_campaign.johto_author_connections import MEMBER, OPPOSITE, authored_graph
from compose_audit import JOHTO_ARCHIVE_SHA256, sha
from johto_lab_compose import AUTHOR_ROOT, MARKER as STAGED, extract
from projection import map_file
from verify_fixture import loads, require

MARKER = "MAPID_JOHTO_JR06A_42_AUTHOR_EDGES_PROJECTED_OK"


def components(adj):
    unseen=set(adj)
    chunks=[]
    while unseen:
        first=min(unseen)
        pending=[first]
        curr={first}
        unseen.remove(first)
        while pending:
            for cell in sorted(adj[pending.pop()] & unseen):
                unseen.remove(cell)
                curr.add(cell)
                pending.append(cell)
        chunks.append(sorted(curr))
    return sorted(chunks,key=lambda c:(-len(c),c))


def main(tool,archive,source,stage,stage_report,connections,report):
    require(not connections.exists() and not report.exists() and
            archive.stat().st_size==8_330_075 and sha(archive.read_bytes())==JOHTO_ARCHIVE_SHA256,
            "invalid graph inputs or outputs already exist")
    staged = json.loads(stage_report.read_text(encoding="utf-8"))
    require(staged["marker"]==STAGED and staged["author_sha256"]==JOHTO_ARCHIVE_SHA256 and
            staged["reindexed"]==74 and staged["legacy_aliases"]==[],"missing verified terrain stage")
    table=json.loads((QA/"johto_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    mapping={r["source_id"]:r["id"] for r in table}
    ids=set(range(1000,1074))
    require(set(mapping)==set(range(79,153)) and set(mapping.values())==ids and
            (mapping[83],mapping[113])==(1000,1001),"candidate namespace changed")
    for src,dst in mapping.items():
        raw=(stage/"Data"/map_file(dst)).read_bytes()
        require(staged["maps"][str(dst)]=={"source":src,"map_sha256":sha(raw)} and
                not loads(raw).attrs["@events"],"staged map changed or contains campaign events")
    member=MEMBER.removeprefix(AUTHOR_ROOT+"/")
    require(member=="PBS v16 - v21/map_connections.txt","unexpected source edge member")
    extract(tool,archive,source,[member])
    author=(source/member).read_bytes()
    graph=authored_graph(author)
    require(graph["source_archive_sha256"]==JOHTO_ARCHIVE_SHA256,"connection provenance drift")
    original,projected=[],[]
    reciprocal=set()
    adj={n:set() for n in ids}
    for r in graph["connections"]:
        a,side_a,x,b,side_b,y=(r[k] for k in
            ("from_id","from_edge","from_offset","to_id","to_edge","to_offset"))
        m,n=mapping[a],mapping[b]
        row=(m,side_a,x,n,side_b,y)
        require(m!=n and m in ids and n in ids and OPPOSITE[side_a]==side_b and
                type(x) is int and type(y) is int and min(x,y)>=0 and row not in reciprocal and
                (*row[3:],*row[:3]) not in reciprocal,"bad projected edge")
        reciprocal.add(row)
        original.append((a,side_a,x,b,side_b,y))
        projected.append(row)
        adj[m].add(n)
        adj[n].add(m)
    require(len(projected)==42 and (1001,"North",0,1000,"South",0) in reciprocal,
            "missing prior certified seam or wrong edge count")
    by_project={dest:old for old,dest in mapping.items()}
    reversal=[(by_project[m],a,x,by_project[n],b,y) for m,a,x,n,b,y in projected]
    require(reversal==original,"non-ID graph fields changed")
    chunks=components(adj)
    linked=sum(bool(v) for v in adj.values())
    raw=("\n".join(",".join(map(str,row)) for row in projected)+"\n").encode("ascii")
    with connections.open("xb") as f:
        f.write(raw)
    result={"marker":MARKER,"source_pbs_sha256":sha(author),"extended_pbs_sha256":sha(raw),
            "edges":42,"nodes":74,"linked_nodes":linked,"components":chunks,
            "component_count":len(chunks),"isolated_nodes":74-linked,"largest_component":len(chunks[0]),
            "runtime_compiled":False,"walkability_verified_in_this_run":False}
    with report.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER, "linked="+str(linked), "components="+str(len(chunks)),
          "isolated="+str(74-linked), "largest="+str(len(chunks[0])))


if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
