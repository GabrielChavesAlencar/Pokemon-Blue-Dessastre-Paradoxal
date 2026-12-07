"""Read-only exact opt-in 992 postcompiler receipt. No engine or install writes."""
from dataclasses import dataclass
from hashlib import sha256
import re

from mapid_bianca_compile_preflight import (INDEX_SHA, PROVIDER_SHA, TRAVEL_SHA,
                                            plan_for)
from mapid_bianca_profile import TRAVEL_CALL
from scripts.mapid_windows.physical_prologue_package import verify_compiled_prologue_controls
from qa.mapid_lab.android_integrated_compile_receipt_doors import HOENN_SIMPLE_DOORS, verify_hoenn_map_change
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, loads, text

OPT_IN="UNOVA_BIANCA_4078_POSTCOMPILE_RECEIPT_V1"
PRE_OPT="UNOVA_BIANCA_4078_COMPILER_PREFLIGHT_V1"
INDEX="Data/MapInfos.rxdata"
PLUGIN="Plugins/ZZZZ Blue Story and Presentation/"
START=PLUGIN+"RegionStart.rb"
TRAVEL=PLUGIN+"RegionTravel.rb"
TITLE=PLUGIN+"TitleKanto.rb"
ARCHIVE="Data/Scripts.rxdata"
PHASE="Data/blue-mapid-setup-compile-stage.txt"
RECEIPT="Data/blue-mapid-setup-compiled.txt"
BLOCKED={"Data/blue-compile-request.txt","Data/blue-mapid-setup-compile-error.txt"}
CONNECTIONS="Data/map_connections.dat"
METADATA="Data/map_metadata.dat"
ENCOUNTERS="Data/encounters.dat"
HOME="Data/metadata.dat"
TOWN="Data/town_map.dat"
CONTROLS={CONNECTIONS,METADATA,ENCOUNTERS,HOME,TOWN}
KALOS=set(range(5000,5011))
SINNOH={3000,3001,3002,3003,3005,3009}
CANONICAL=re.compile(r"Data/Map([0-9]{3,5})\.rxdata\Z")


def need(ok,why):
    if not ok:
        raise ValueError(why)


def dg(raw):
    need(type(raw) is bytes and 0<len(raw)<=32_000_000,"missing or invalid receipt bytes")
    return sha256(raw).hexdigest()


def map_name(mid):
    return f"Data/Map{mid:03d}.rxdata"


def physical_ids(raw_names):
    """Validate independent enumeration of physical Data/Map<number>.rxdata paths."""
    seen={}
    for name in raw_names:
        need(type(name) is str, "non-string physical path")
        m=CANONICAL.fullmatch(name)
        need(m is not None,"noncanonical archive name: "+name)
        mid=int(m[1])
        need(name==map_name(mid) and mid not in seen and 1<=mid<=10000,"aliased physical archive: "+name)
        seen[mid]=name
    return seen


@dataclass(frozen=True)
class Expected:
    baseline: tuple
    index: bytes
    maps: tuple                   # Immutable (physical path, trusted source digest)
    hoenn_preimages: tuple        # Immutable (owned path, exact source bytes)
    controls: tuple               # Immutable independent reviewed 991 geography digests
    retained_plugins: tuple
    compiler_archive_sha256: str
    nonce: str
    source_kind: str


def _seal(*,baseline,source_index,source_files,kalos_targets,reviewed_controls,
          retained_plugins,compiler_archive_sha256,nonce,source_kind):
    idx=loads(source_index)
    need(type(idx) is dict,"malformed MapInfos")
    paths=physical_ids(source_files)
    plan=plan_for(baseline,idx,paths,option=PRE_OPT)
    need(kalos_targets.keys()=={map_name(mid) for mid in KALOS} and
         reviewed_controls.keys()==CONTROLS and retained_plugins.keys()=={START,TRAVEL,TITLE},
         "wrong independent Kalos, compiled control or retained plugin leases")
    need(re.fullmatch(r"[0-9a-f]{64}",compiler_archive_sha256) is not None and
         re.fullmatch(r"[0-9a-f]{48}",nonce) is not None,"invalid compiler archive lease or nonce")
    maps={rel:dg(raw) for rel,raw in source_files.items()}
    for rel,overlay in kalos_targets.items():
        need(dg(overlay)!=maps[rel],"Kalos expected final overlay equals original terrain")
        maps[rel]=dg(overlay)
    return Expected(plan["before"]["expected_ids"],source_index,tuple(sorted(maps.items())),
                    tuple(sorted((p,source_files[p]) for p in HOENN_SIMPLE_DOORS)),
                    tuple(sorted((p,dg(b)) for p,b in reviewed_controls.items())),
                    tuple(sorted((p,dg(b)) for p,b in retained_plugins.items())),
                    compiler_archive_sha256,nonce,source_kind)


def seal_authenticated_source(*,baseline,source_index,source_files,kalos_targets,reviewed_controls,
                              retained_plugins,compiler_archive_sha256,nonce,source_facts,preflight_facts,
                              option=None):
    """Only trusted source/staging caller data; never build expectations from the observed output."""
    need(option==OPT_IN,"992 postcompile receipt requires explicit opt-in")
    need(dg(source_index)==INDEX_SHA==source_facts.get("actual_index_sha256")==
         preflight_facts.get("unchanged_source_index_sha256") and
         source_facts.get("profile_applied_to_actual_source") is True and
         source_facts.get("preserved_unova_doors")==12 and source_facts.get("candidate_maps")==992 and
         preflight_facts.get("authenticated_maps")==992 and preflight_facts.get("compile_pending") is True and
         preflight_facts.get("native_compiler_run") is False and
         preflight_facts.get("detached_archive_sha256")==compiler_archive_sha256,
         "source or compiler preflight is not the authenticated 992 build")
    need(dg(retained_plugins[TRAVEL])==TRAVEL_SHA and dg(retained_plugins[START])==PROVIDER_SHA and
         retained_plugins[TRAVEL].count(TRAVEL_CALL)==5 and
         dg(source_files[map_name(1074)])==source_facts.get("elm1074_sha256") and
         dg(source_files[map_name(9077)])==source_facts.get("decades9077_sha256"),"old player/travel anchors drifted")
    return _seal(baseline=baseline,source_index=source_index,source_files=source_files,
                 kalos_targets=kalos_targets,reviewed_controls=reviewed_controls,retained_plugins=retained_plugins,
                 compiler_archive_sha256=compiler_archive_sha256,nonce=nonce,source_kind="authenticated-992")


def attrs(row,klass):
    need(isinstance(row,RubyObject) and row.name==klass,"wrong compiled data class: "+klass)
    return row.attrs


def verify_old_controls(lease,idx,physical,observed):
    """Preserve existing projection/verifiers. Only decoder inputs are projected, not disk files."""
    legacy={mid:row for mid,row in idx.items() if mid!=4078}
    result=verify_compiled_prologue_controls(before_ids=lease.baseline,game_index=serialize(legacy),
        physical_ids=set(physical)-{4078},metadata_bytes=observed[METADATA],connection_bytes=observed[CONNECTIONS])
    need(result["map_count"]==991 and result["compiled_connections"]==110,"legacy geography proof did not pass")
    metadata=loads(observed[METADATA])
    need(all(type(mid) is int and mid in legacy and attrs(row,"GameData::MapMetadata")["@id"]==mid
             for mid,row in metadata.items()),"unknown, inconsistent or newly claimed metadata")
    t={n:metadata[n].attrs for n in (4002,2000,2002,2003,2004)}
    need(text(t[4002].get("@real_name"))=="Nuvema Town" and t[4002].get("@outdoor_map") is True and
         text(t[2000].get("@real_name"))=="Vila Littleroot" and t[2000].get("@outdoor_map") is True and
         t[2000].get("@snap_edges") is True and text(t[2004].get("@real_name"))=="Casa do jogador" and
         not t[2004].get("@snap_edges") and not t[2004].get("@outdoor_map") and
         t[2002].get("@dive_map_id")==2003 and t[2003].get("@dive_map_id") is None,
         "compiled Nuvema/Hoenn metadata drifted")
    decades={i for i in physical if 9000<=i<10000}
    encounters=loads(observed[ENCOUNTERS])
    base_records=[(key,attrs(row,"GameData::Encounter")) for key,row in encounters.items()
                  if attrs(row,"GameData::Encounter").get("@pbs_file_suffix") in ("",b"")]
    home=attrs(loads(observed[HOME])[0],"GameData::Metadata").get("@home")
    town_info=loads(observed[TOWN])
    destinations=[point[4] for row in town_info.values() for point in attrs(row,"GameData::TownMap")["@point"]
                  if len(point)>4 and point[4]]
    need(len(decades)==207 and len(encounters)==789 and len(base_records)==749 and
         all(row["@map"] in decades and str(k)==f'{row["@map"]}_{row["@version"]}' and row["@id"]==k
             for k,row in base_records) and
         len(set(metadata)&decades)==184 and home==[9032,12,16,2] and len(destinations)==101 and
         set(destinations)<=decades,"compiled Decades encounters, maps, spawn or town links differ")
    need(not any(4078 in (row[0],row[3]) for row in loads(observed[CONNECTIONS])),
         "Bianca house should not add a seamless connection")
    return result


def _verify(lease,observed,*,physical_names,present_markers):
    actual=physical_ids(physical_names)
    planned=dict(lease.maps)
    plugins=dict(lease.retained_plugins)
    output_files=set(planned)|set(plugins)|CONTROLS|{INDEX,ARCHIVE,RECEIPT,PHASE}
    need(actual.keys()=={int(CANONICAL.fullmatch(path)[1]) for path in planned} and
         set(observed)==output_files and not (set(present_markers)&BLOCKED),
         "extra, missing or aliased archive/output, compile still pending, or compiler error")
    need(observed[INDEX]==lease.index and observed[PHASE]==b"geography" and
         observed[RECEIPT]==(lease.nonce+",42,2,2,1,20").encode("ascii") and
         dg(observed[ARCHIVE])==lease.compiler_archive_sha256,
         "stale compilation phase, nonce, archive or indexed ownership")
    idx=loads(observed[INDEX])
    plan_for(lease.baseline,idx,actual,option=PRE_OPT)
    for path,expected in (dict(lease.controls)|plugins).items():
        need(dg(observed[path])==expected,"unexpected compiled control or plugin mutation: "+path)
    normalized=[]
    for path,d in planned.items():
        if dg(observed[path])==d:
            continue
        need(path in HOENN_SIMPLE_DOORS,"unexplained compiled map mutation: "+path)
        verify_hoenn_map_change(path,dict(lease.hoenn_preimages)[path],observed[path])
        normalized.append(path)
    legacy=verify_old_controls(lease,idx,actual,observed)
    return {"map_count":992,"legacy_scope_rechecked":legacy["map_count"],"connections":110,
            "legacy_metadata_count":372,"elm1074_retained":True,"decades9077_retained":True,
            "prior_sinnoh_maps_byte_checked":len(SINNOH),"prior_unova":list(range(4000,4007)),
            "normalized_hoenn":normalized,"source_kind":lease.source_kind,
            "compiler_output_structure_valid":True,"native_gameplay_verified":False,
            "engine_provenance_inferred":False,"installable":False,"published":False}


def verify_opt_in(expected,observed,*,physical_names,present_markers,option=None):
    need(option==OPT_IN and type(expected) is Expected and expected.source_kind=="authenticated-992",
         "authentic opt-in 992 source receipt required")
    pins=dict(expected.retained_plugins)
    need(dg(expected.index)==INDEX_SHA and pins.get(START)==PROVIDER_SHA and pins.get(TRAVEL)==TRAVEL_SHA,
         "lease is not bound to the authentic source index and provider")
    return _verify(expected,observed,physical_names=physical_names,present_markers=present_markers)


def observe_disposable_directory(expected,root,*,option=None):
    """Observe an already-produced isolated compiler result; no files are copied or written."""
    from pathlib import Path
    need(option==OPT_IN and type(expected) is Expected and expected.source_kind=="authenticated-992",
         "authentic explicit opt-in required before opening files")
    root=Path(root)
    need(root.is_absolute() and root.resolve(strict=True)==root and not root.is_symlink() and root.is_dir(),
         "noncanonical isolated receipt root")

    def read(rel):
        path=root/rel
        need(path.resolve(strict=True)==path and not path.is_symlink() and path.is_file() and
             0<path.stat().st_size<=32_000_000,"unsafe receipt input: "+rel)
        return path.read_bytes()

    data=root/"Data"
    need(data.resolve(strict=True)==data and data.is_dir(),"noncanonical compiler Data directory")
    names=[f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"map[0-9]+\.rxdata",p.name,re.I)]
    physical_ids(names)
    selected=set(names)|set(dict(expected.retained_plugins))|CONTROLS|{INDEX,ARCHIVE,RECEIPT,PHASE}
    present={p for p in BLOCKED if (root/p).exists() or (root/p).is_symlink()}
    need(not present,"compiler request still pending or compiler reported an error")
    return verify_opt_in(expected,{p:read(p) for p in selected},physical_names=names,
                         present_markers=present,option=option)
