"""Index-only projection after an authentic IB02 audit; no runtime mount."""
from hashlib import sha256
from build_johto_events import ruby
from source_inventory import loads, require
from stage import serialize
from un01_integrated_agent_shape import trial_delta

def project(index_bytes, receipt):
    require(receipt["baseline_maps"]==990 and receipt["audited_doors"]==12 and
            receipt["nuvema"]==4002 and receipt["conflicts"]==[] and
            receipt["index_sha256"]==sha256(index_bytes).hexdigest(),
            "projection requires the exact accepted baseline bytes")
    base=loads(index_bytes)
    expect=trial_delta(set(base))
    candidate=dict(base)
    order=max(e.attrs["@order"] for e in base.values())
    for i,(mid,parent,title) in enumerate(((4078,4002,b"[Unova QA] Casa da Bianca"),
                                          (4047,4005,b"[Unova QA] Rota 2")),1):
        candidate[mid]=ruby("RPG::MapInfo",name=title,parent_id=parent,order=order+i,
                            expanded=False,scroll_x=0,scroll_y=0)
    encoded=serialize(candidate)
    decoded=loads(encoded)
    require(set(decoded)==expect and all(decoded[k]==v for k,v in base.items()) and
            [decoded[k].attrs["@parent_id"] for k in (4078,4047)]==[4002,4005],
            "projection changed original entries, Nuvema or parent chain")
    return {"baseline_sha256":receipt["index_sha256"],"projection_sha256":sha256(encoded).hexdigest(),
            "original_entries_preserved":len(base),"projected_entries":len(decoded),
            "proposed_unova_only":[4047,4078],"mount_performed":False,"agent_runtime_tested":False,
            "can_install":False}
