"""Recompile only the owned Android copy stopped at the known output-read failure."""
import re

from qa.mapid_lab.android_compiler_output_receipt import MAX_BYTES
from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED, verify_output_family
from qa.mapid_lab.android_integrated_compile_receipt import (
    ENGINE_REQUEST, ERROR, OUTPUT, RECEIPT, STAGE, record, require,
)
from qa.mapid_lab.android_joiplay_digest_retry_session import _migrate
from qa.mapid_lab.android_native_regional_retry_plan import _plan
from qa.mapid_lab.android_native_stable_output import patch_stable_output

LEASE="joiplay-native-stable-output-v1.json"
EXPECTED={
    "Data/map_metadata.dat":dict(size=50207,sha256="9a78ccd5bb5f447d559a136b1d76d1f900048d19bc01be05bf8a0f1c0793aeff"),
    "Data/map_connections.dat":dict(size=2070,sha256="9d42c6d5906c7efee2b19e610633241540b1ed2244034e6221e34fe55b9ef5b4"),
    "Data/metadata.dat":dict(size=455,sha256="17db49a6efcee963cd225563ae1903d821f5051aa307d4a51fe48a8a117a1f59"),
    "Data/messages_game.dat":dict(size=1719276,sha256="9fcf8eb9b33ba6410074977e350ec3dfaa232d1bcf4ded14e2f5985d2846a54f"),
}
FIRST=re.compile(rb"Section404:[1-9][0-9]{0,3}:in [\x60']block \(2 levels\) in mainFunctionDebug': Android output changed: Data/messages_game\.dat \(RuntimeError\)")


def require_known_stopped_output(owner, public, expected=EXPECTED):
    require(public[STAGE]==b"geography" and public[ENGINE_REQUEST] is None and
            public[RECEIPT] is None and public[OUTPUT] is None,"compiler did not stop before writing a receipt")
    error=public[ERROR]
    require(type(error) is bytes and 0<len(error)<=8192,"missing native output-read evidence")
    lines=error.splitlines()
    require(bool(FIRST.fullmatch(lines[0])) and 2<=len(lines)<=21 and
            all(line.startswith(b"\tfrom ") for line in lines[1:]),"not the specific Android messages read failure")
    require(expected.keys()==EXPECTED.keys(),"incomplete observed failure signature")
    for path in STATIC_AUDITED:
        observed=public[path]
        require(type(observed) is bytes and 2<=len(observed)<=MAX_BYTES,"missing typed native output: "+path)
        verify_output_family(path, observed)
    for path,meta in expected.items():
        require(record(public[path])==meta,"native output differs from the observed stopped compilation: "+path)


def plan(source,owner,transport,journal,private,public):
    return _plan(source,owner,transport,journal,private,public,
                 check=require_known_stopped_output,
                 patch=lambda s,o,archive,files:patch_stable_output(s,o,archive))


def migrate(private_stage, download_dir, journal_parent, *, source, owner, checkpoint=None):
    return _migrate(private_stage,download_dir,journal_parent,source=source,owner=owner,
                    checkpoint=checkpoint,lease=LEASE,planner=plan)
