"""Reconstruct three exact IB02 terrain preimages verified by the integrated 990-map run."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from hoenn_physical_birch_source import authored_scope, need, read_ball, sha, verify_ball
from hoenn_physical_birch_home import MAP_PATHS, mom_art
from hoenn_physical_birch_package import IB02_PREIMAGES, assert_historical_ib02_preimages, _build_from_authorized_inputs
from server.ruby_marshal import loads
from stage import serialize

REPORT_ARTIFACT=15656633292
REPORT_RUN=46975784008
REPORT_SHA="5d77f77f18a8799fc472808f324e67c8cccf1fd068214a54894865a6a0a7e651"
REPORT_SIZE=36945
MAP_INPUTS=dict(zip(MAP_PATHS,(7,8,101)))
STANDALONE_SLOTS={
    "Data/Map2000.rxdata":28,
    "Data/Map2001.rxdata":28,
    "Data/Map2004.rxdata":29,
}


def pinned_report(raw):
    need(len(raw)==REPORT_SIZE and sha(raw)==REPORT_SHA,"IB03 reports archive digest mismatch")
    with ZipFile(BytesIO(raw)) as z:
        allow={"blue-mapid-ia01.json","blue-mapid-ib02.json","blue-mapid-ib03.json"}
        need(set(z.namelist())==allow and len(z.infolist())==len(allow) and
             all(i.file_size<=250_000 for i in z.infolist()),"unexpected files in historical reports")
        rec=json.loads(z.read("blue-mapid-ib02.json"))
        native=json.loads(z.read("blue-mapid-ib03.json"))
    need(rec["marker"]=="MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK" and
         rec["maps_indexed"]==990 and rec["hoenn"]==211 and not rec["unmounted"] and rec["native_terrain_loads"]==0,
         "not the authentic integrated six-region IB02 report")
    slots={int(src):dest for src,dest in rec["hoenn_palette_slots"].items()}
    need(all(type(dest) is int and dest>=0 for dest in slots.values()) and len(set(slots.values()))==len(slots),
         "ambiguous Hoenn palette reverse lookup")
    return rec,slots,native


def reconstruct(raw_map,slot):
    # This mimics only the exact HR05 geometry normalization and final IB02
    # serialization for Hoenn. The published digest, not this mimic, is authority.
    o=deepcopy(raw_map)
    o.attrs["@tileset_id"]=slot
    o.attrs["@events"]={}
    o.attrs["@encounter_list"]=[]
    o.attrs["@autoplay_bgm"]=o.attrs["@autoplay_bgs"]=False
    for audio in ("@bgm","@bgs"):
        o.attrs[audio].attrs["@name"]=b""
    return serialize(o)


def compatible_preimages(maps,rec,slots):
    evidence={}
    data={}
    for path,source in MAP_INPUTS.items():
        donor=maps[source]
        expected=rec["staged_sha256"][path]
        scale=[(standalone,joined,reconstruct(donor,joined)) for standalone,joined in slots.items()]
        matches=[(standalone,joined,candidate) for standalone,joined,candidate in scale if sha(candidate)==expected]
        need(len(matches)==1,f"no unique original IB02 byte match for {path}")
        standalone,joined,packed=matches[0]
        data[path]=packed
        evidence[path]=dict(source_tileset=donor.attrs["@tileset_id"],
                           standalone_tileset=standalone,ib02_tileset=joined,preimage_sha256=expected)
    return data,evidence


def prove(report=None):
    maps,tiles,_=authored_scope()
    data={p:reconstruct(maps[i],IB02_PREIMAGES[p][1]) for p,i in MAP_INPUTS.items()}
    evidence={
        p:dict(source_tileset=maps[i].attrs["@tileset_id"],standalone_tileset=STANDALONE_SLOTS[p],
               ib02_tileset=IB02_PREIMAGES[p][1],preimage_sha256=IB02_PREIMAGES[p][0])
        for p,i in MAP_INPUTS.items()
    }
    assert_historical_ib02_preimages(data)
    if report is not None:
        rec,slots,native=pinned_report(report)
        from_archive,derived=compatible_preimages(maps,rec,slots)
        need(from_archive==data and evidence==derived and
             native.get("marker")=="MAPID_INTEGRATED_IB03_ALL_990_NATIVE_LOADS_OK", "pinned report drift")
    for p,i in MAP_INPUTS.items():
        standalone={**data,p:reconstruct(maps[i],STANDALONE_SLOTS[p])}
        try:
            assert_historical_ib02_preimages(standalone)
        except ValueError:
            pass
        else:
            raise ValueError(f"guard accepted wrong standalone palette at {p}")
    package=_build_from_authorized_inputs(data,maps,tiles,mom_art(maps[8].attrs["@events"]),verify_ball(read_ball()))
    for path,packed in package.map_bytes.items():
        before,after=loads(data[path]).attrs,loads(packed).attrs
        need(before["@tileset_id"]==after["@tileset_id"]==evidence[path]["ib02_tileset"] and
             {k:v for k,v in before.items() if k!="@events"}=={k:v for k,v in after.items() if k!="@events"} and
             package.manifest()["map_entries"][path]["source_projected_sha256"]==evidence[path]["preimage_sha256"],
             f"candidate changed real integrated palette or attributes: {path}")
        evidence[path]["candidate_sha256"]=sha(packed)
    covered=all(row["standalone_tileset"]!=row["ib02_tileset"] for row in evidence.values())
    need(covered,"an unshifted map would weaken expected IB02 palette migration evidence")
    return dict(marker="MAPID_HOENN_IB02_OPENING_PRESERVES_EXACT_JOINED_PALETTES",
                source=dict(run=REPORT_RUN,artifact=REPORT_ARTIFACT,zip_sha256=REPORT_SHA,
                            native_report_marker="MAPID_INTEGRATED_IB03_ALL_990_NATIVE_LOADS_OK",
                            archive_rechecked=report is not None),maps=evidence,
                standalone_slots_refused=3,added_control_or_palette_files=False,installed=False,native_retested=False)


if __name__=="__main__":
    print(json.dumps(prove(Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else None),ensure_ascii=False,sort_keys=True))
