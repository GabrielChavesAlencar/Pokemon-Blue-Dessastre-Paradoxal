"""R07 visual QA packets: use approved masters, role grid, and gated bridge geometry."""
from pathlib import Path
import json
import sys

import kalos_windows_r06_cross_approval as approved
from kalos_windows_r06_atlas_projection import projection
from kalos_r07_bridge_next_inputs import E, W, EPORT, WPORT, SEALED, WALK, ACTORS, check

INPUTS = {
    E: ([37,36], "rgb/r07-v3-leste.png", "4e91e51574762636d6fbcafd533504fc706e39c57aa44fb0d60f2d1dab1c5935", EPORT),
    W: ([111,52], "rgb/r07-v3-oeste.png", "0d90a81aba7e3e66c20bb07fecdeeff1888918c52bdef38e2e5429eb4094e8e6", WPORT),
}

def main(out):
    approved.require(out.is_dir() and not list(out.iterdir()),"expected empty QA stage")
    data = approved.read_json(Path.cwd())[E]
    art = Path("kalos-approved-archive/docs/mapas-aprovados/kalos")
    packets = []
    for mid, (shape, relative, digest, (trigger, landing)) in INPUTS.items():
        evidence = data[str(mid)]
        w,h = shape
        roles = evidence["roles"]
        approved.require(evidence["size"] == shape and len(roles) == h and all(len(r) == w for r in roles),
                         f"approved R07 grid changed {mid}")
        dry = approved.dry_rows(roles, WALK)
        approved.require({trigger,landing} <= dry and not (SEALED[mid]&dry),
                         "blueprinted bridge obstructed or later gates reopened")
        reserved = set(ACTORS[mid].values()) | {trigger}
        paths = {eid: min(check(dry-reserved,landing,a) for a in approved.neighbors(*pos)
                         if a in dry-reserved)
                 for eid,pos in ACTORS[mid].items()}
        produce = projection(mid, art/relative,32,digest,dry,out,shape=shape)
        approved.require(produce["rgb_roundtrip"] and produce["atlas_height_8_columns"]<=16640,
                         "visual packet does not fit previously proven atlas envelope")
        packets.append({**produce,"bridge": [trigger,landing],"actor_approaches":paths,
                        "later_sealed":sorted(SEALED[mid])})
    print("MAPID_KALOS_R07_ATLAS_STAGE_OK " + json.dumps({
        "packets":packets,"west_gate_opened":False,"native":False,"mounted":False,"installer":False,
    },sort_keys=True))

if __name__=="__main__":
    main(Path(sys.argv[1]))
