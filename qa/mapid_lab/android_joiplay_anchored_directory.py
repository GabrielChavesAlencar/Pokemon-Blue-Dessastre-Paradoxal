"""Build repair for JoiPlay's cwd alias, with anchored native filesystem identity."""
from pathlib import PurePosixPath
import re
import zlib

from qa.mapid_lab.android_integrated_compile_boundary import PREFIX, REQUEST
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_script_bridge import entries
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

DOWNLOAD=PurePosixPath("/storage/emulated/0/Download")


def ruby_identity(nonce, root=DOWNLOAD):
    if not re.fullmatch(r"[a-f0-9]{32}",nonce):
        raise ValueError("unexpected exact compile token")
    if not re.fullmatch(r"/[A-Za-z0-9_/-]+",str(root)) or ".." in root.parts:
        raise ValueError("invalid Ruby diagnostic anchor")
    stage=root/(PREFIX+nonce)
    paths=(", ".join('"'+x+'"' for x in ("Data", REQUEST, HANDOFF)))
    return ("(begin; ["+paths+"].all? { |relative| "
            'absolute = "'+str(stage)+'/" + relative; '
            "!File.symlink?(relative) && !File.symlink?(absolute) && "
            "File.realpath(relative) == File.realpath(absolute) && File.identical?(relative, absolute) }; "
            "rescue SystemCallError, ArgumentError; false; end)")


def rebind_exact_archive(raw, nonce):
    """Replace just the two working-directory-name checks in authenticated v2 Main."""
    pinned=ruby_identity(nonce)
    old='File.basename(Dir.pwd) == "'+PREFIX+nonce+'"'
    reader=Marshal(raw)
    rows=reader.read()
    main=[r for r in rows if r[1]==b"Main"]
    if reader.i!=len(raw) or len(main)!=1:
        raise ValueError("no exact v2 Main for directory rebind")
    src=zlib.decompress(main[0][2]).decode("utf-8")
    if (src.count(old)!=2 or pinned in src or src.count('File.binread("'+REQUEST+'")')!=2 or
        src.count("&& android_mapid_verified_handoff")!=2 or
        src.count("# MOBILE_MAPID_ISOLATED_COMPILE")!=1):
        raise ValueError("v2 Main directory guard differs")
    patched=src.replace(old,pinned)
    if patched.count(pinned)!=2 or patched.replace(pinned,old)!=src:
        raise ValueError("directory-only rebind is not exact")
    main[0][2]=RubyString(zlib.compress(patched.encode("utf-8")))
    out=b"\x04\x08"+dump(rows)
    lhs,rhs=entries(raw),entries(out)
    if len(lhs)!=len(rhs) or [a[1] for a,b in zip(lhs,rhs) if a!=b]!=[b"Main"]:
        raise ValueError("unexpected compiler code outside Main")
    return out
