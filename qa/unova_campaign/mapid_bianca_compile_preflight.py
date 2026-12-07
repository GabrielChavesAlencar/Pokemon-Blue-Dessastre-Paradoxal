"""Explicit opt-in preflight for the authenticated Unova 992 compiler boundary."""
import json
import re
import secrets
import subprocess
import zlib

from mapid_bianca_auth_source import check, digest, normal, read_index_files, write_unique
from mapid_bianca_profile import EXPECTED_LEDGER, TRAVEL_CALL, expected_world
from mapid_bianca_source_join import manifest_for

OPT_IN = "UNOVA_BIANCA_4078_COMPILER_PREFLIGHT_V1"
ELM, BIANCA, ROUTE2 = 1074, 4078, 4047
ADDITIONS = frozenset({ELM,BIANCA})
INDEX_SHA = "12940817285d6ca214fdbac28450b20e057133d6e59362a388894694334850de"
TRAVEL_SHA = "17466277ed943cf20ea86fbb39e4b8d3fa8830001bca614a1af9f915e26160dd"
PROVIDER_SHA = "4f0fa4896b3f0d1e8b189886df2d73bbc2574dc3b8c00748b942a5164a02e0eb"
REQUEST = "Data/blue-compile-request.txt"


def plan_for(baseline,indexed,physical,*,option=None):
    check(option==OPT_IN,"992 compiler candidate needs explicit isolated opt-in")
    before,after,files=[manifest_for(x) for x in (baseline,indexed,physical)]
    base,live=set(before["expected_ids"]),set(after["expected_ids"])
    check(before["expected_count"]==990 and not (ADDITIONS&base) and after==files and
          after["expected_count"]==992 and live==base|ADDITIONS and ROUTE2 not in live,
          "wrong exact 990 + {1074,4078} index or physical set")
    check(expected_world(base|{ELM},live)==after and after["keys_sha256"]==EXPECTED_LEDGER,"foreign key set")
    return {"option":OPT_IN,"before":before,"after":after,"added":sorted(ADDITIONS)}


def ruby_ids(items):
    return "["+",".join(map(str,items))+"]"


def main_from(archive):
    from scripts.official_rules.prepare_restore import Marshal
    m=Marshal(archive)
    rows=m.read()
    found=[r for r in rows if r[1]==b"Main"]
    check(m.i==len(archive) and len(found)==1,"archived Main control missing")
    return rows,found[0],zlib.decompress(found[0][2]).decode("utf-8")


def render_candidate(stock,nonce,*,baseline,current,physical,option=None):
    """Return detached archive bytes. The normal inject implementation is untouched."""
    from scripts.mapid_windows.runtime_prepare import inject
    from scripts.official_rules.prepare_restore import RubyString,dump
    plan=plan_for(baseline,current,physical,option=option)
    check(re.fullmatch(r"[0-9a-f]{48}",nonce) is not None,"wrong isolated compiler nonce")
    ids=plan["after"]["expected_ids"]
    legacy=tuple(x for x in ids if x!=BIANCA)
    ordinary=inject(stock,nonce,physical_ids=legacy)
    rows,main,text=main_from(ordinary)
    prior='load_data("Data/MapInfos.rxdata").keys.sort == '+ruby_ids(legacy)
    new=('(unova_compile_index = load_data("Data/MapInfos.rxdata")).is_a?(Hash) && '
         'unova_compile_index.keys.all? { |mid| mid.is_a?(Integer) } && '
         'unova_compile_index.keys.sort == '+ruby_ids(ids))
    check(text.count(prior)==1 and 'compile_elm_start("Data/blue-mapid-elm-metadata.txt")' in text and
          all(x in text for x in ("compiler has not consumed request","wrong build context",
                                  "unexpected compiled regions","compile_unova")),
          "strict original boundary not identified")
    rewritten=text.replace(prior,new,1)
    check(rewritten.replace(new,prior,1)==text,"more than one native boundary condition changed")
    main[2]=RubyString(zlib.compress(rewritten.encode("utf-8")))
    candidate=b"\x04\x08"+dump(rows)
    reread,_,verify=main_from(candidate)
    check(verify==rewritten and [(r[0],r[1],r[2]) for r in rows if r[1]!=b"Main"]==
          [(r[0],r[1],r[2]) for r in reread if r[1]!=b"Main"],"serialized archive drift")
    return candidate,plan,new


def preflight(mounted,tmp,source_990,facts):
    """Operate only after the authenticated, isolated source-mount routine in this runner."""
    from scripts.mapid_windows import runtime_prepare
    from scripts.mapid_windows.regional_start_stage import PLUGIN
    from server.ruby_marshal import loads
    from source_inventory import git_blob
    index=normal(mounted/"Data/MapInfos.rxdata",mounted)
    paths=read_index_files(mounted)
    idx=loads(index)
    actual=set(idx)
    baseline=set(source_990)
    check(facts["profile_applied_to_actual_source"] is True and not facts["native"] and
          facts["preserved_unova_doors"]==12 and facts["unchanged_travel_sites"]==5 and
          digest(index)==facts["actual_index_sha256"]==INDEX_SHA,"authenticated 992 source evidence differs")
    travel=normal(mounted/PLUGIN/"RegionTravel.rb",mounted)
    start=normal(mounted/PLUGIN/"RegionStart.rb",mounted)
    check(digest(travel)==TRAVEL_SHA and travel.count(TRAVEL_CALL)==5 and digest(start)==PROVIDER_SHA
          and digest(normal(paths[1074],mounted))==facts["elm1074_sha256"]
          and digest(normal(paths[9077],mounted))==facts["decades9077_sha256"],"source provider, anchors or old travel drift")
    name="Data/Scripts.rxdata"
    stock=normal(mounted/name,mounted)
    pending=normal(mounted/REQUEST,mounted)
    check(pending.strip()==b"compile" and not (mounted/runtime_prepare.RECEIPT).exists(),
          "source already escaped pending compilation")
    runtime_path=runtime_prepare.ROOT/"scripts/mapid_windows/runtime_prepare.py"
    owner=normal(runtime_path,runtime_prepare.ROOT)
    check(git_blob(owner)=="50662d4ce0795252555c42c8da9ff656858bc612","default injector source differs")
    nonce=secrets.token_hex(24)
    try:
        runtime_prepare.inject(stock,nonce,physical_ids=tuple(sorted(actual)))
    except RuntimeError as err:
        check(str(err)=="unexpected physical prologue index proof","default 991 path failed for another reason")
    else:
        raise ValueError("compiled default unexpectedly accepted 992")
    rejected=0
    for old,now,files,option in (
        (baseline,actual,actual,None),(baseline,actual-{4078},actual-{4078},OPT_IN),
        (baseline,actual|{4079},actual|{4079},OPT_IN),
        (baseline,actual-{9077}|{8999},actual-{9077}|{8999},OPT_IN),
        (baseline-{9077}|{8999},actual-{9077}|{8999},actual-{9077}|{8999},OPT_IN),
        (baseline,actual,actual-{4078}|{4079},OPT_IN),
        (baseline,actual-{1074}|{1075},actual-{1074}|{1075},OPT_IN),
        (baseline,actual-{4078}|{4047},actual-{4078}|{4047},OPT_IN),
    ):
        try:
            plan_for(old,now,files,option=option)
        except ValueError:
            rejected+=1
        else:
            raise ValueError("unauthorized compiler inputs passed")
    archive,policy,expression=render_candidate(stock,nonce,baseline=baseline,current=actual,physical=paths,option=OPT_IN)
    # Execute ONLY the rendered predicate in Ruby; not Main, any plugin, the compiler or Game.exe.
    probe="""values = JSON.parse(STDIN.read)
expr = values.fetch("expr")
ordered = values.fetch("keys")
def load_data(path)
  raise "scope" unless path == "Data/MapInfos.rxdata"
  $mapid_fixture
end
[ordered, ordered-[4078], ordered+[4079], ordered-[9077]+[8999],
 ordered-[1074]+[1074.0], ordered-[4078]+["4078"]].each_with_index do |ids, i|
  $mapid_fixture = ids.to_h { |id| [id, true] }
  raise "compiled predicate false acceptance" unless !!eval(expr) == i.zero?
end
"""
    subprocess.run(["ruby","-rjson","-e",probe],
                   input=json.dumps({"expr":expression,"keys":sorted(actual)}),text=True,check=True,timeout=30)
    dest=tmp/"unova-992-compiler-preflight"
    dest.mkdir()
    write_unique(dest,"Scripts.rxdata",archive)
    _,_,ruby=main_from(archive)
    write_unique(dest,"main-syntax-only.rb",ruby.encode("utf-8"))
    subprocess.run(["ruby","-c",str(dest/"main-syntax-only.rb")],check=True,timeout=30)
    check(normal(mounted/name,mounted)==stock and normal(mounted/REQUEST,mounted)==pending and
          normal(mounted/PLUGIN/"RegionTravel.rb",mounted)==travel and
          normal(runtime_path,runtime_prepare.ROOT)==owner and not (mounted/runtime_prepare.RECEIPT).exists(),
          "detached probe mutated default source, staged archive, travel or pending compile")
    return {
        "authenticated_maps":len(paths),"added":policy["added"],"keys_sha256":policy["after"]["keys_sha256"],
        "explicit_option":policy["option"],"legacy_991_default_rejects_992":True,
        "preflight_negatives":rejected,"ruby_predicate_negatives":5,"unchanged_travel_sites":5,
        "detached_archive_sha256":digest(archive),"unchanged_source_index_sha256":digest(index),
        "preserved_prior_unova_doors":facts["preserved_unova_doors"],"route4047_mounted":False,
        "default_injector_modified":False,"installed_archive_modified":False,
        "compile_pending":True,"native_compiler_run":False,"artifact_published":False,
    }
