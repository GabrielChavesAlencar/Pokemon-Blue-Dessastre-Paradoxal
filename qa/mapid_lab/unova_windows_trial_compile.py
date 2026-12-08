"""Detached compiler-only adapter, never called by the regular Windows installer."""
import re
import zlib

from qa.mapid_lab.unova_windows_trial_scope import BIANCA, ROUTE2_OPTION, plan, plan_route2, require
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump


def rows(raw):
    m=Marshal(raw)
    result=m.read()
    require(type(result) is list and m.i==len(raw) and len([r for r in result if r[1]==b"Main"])==1,
            "compiler archive has no exact Main")
    return result


def guard(ids):
    return 'load_data("Data/MapInfos.rxdata").keys.sort == ['+",".join(map(str,sorted(ids)))+']'


def expand_compiler_archive(compiled_991, before, indexed, physical, *, nonce, opt_in):
    scope=(plan_route2 if opt_in==ROUTE2_OPTION else plan)(before,indexed,physical,opt_in=opt_in)
    require(type(nonce) is str and re.fullmatch(r"[0-9a-f]{32}",nonce) is not None,
            "wrong native Windows build nonce")
    prefix=rows(compiled_991)
    main=next(x for x in prefix if x[1]==b"Main")
    src=zlib.decompress(main[2]).decode("utf-8")
    old=guard(before)
    new=guard(scope.ids)
    require(src.count(old)==1 and new not in src and
            src.count('ENV["BLUE_MAPID_SETUP_NONCE"] == "'+nonce+'"')==1 and
            src.count("BlueMapIDCompileGeography.compile_elm_start(")==1 and
            src.count('File.exist?("Data/blue-compile-request.txt")')==1 and
            src.count("counts == [42,2,2,1,20]")==1,
            "unexpected 991 compiler controls")
    patched=src.replace(old,new)
    require(patched.count(new)==1 and patched.replace(new,old)==src and BIANCA in scope.ids,
            "the compiler index must be the only change to source")
    main[2]=RubyString(zlib.compress(patched.encode("utf-8")))
    archive=b"\x04\x08"+dump(prefix)
    require(rows(archive)==prefix,"compiler archive did not roundtrip")
    require([a[1] for a,b in zip(rows(compiled_991),prefix) if a!=b]==[b"Main"],
            "other compiler sections changed")
    return archive
