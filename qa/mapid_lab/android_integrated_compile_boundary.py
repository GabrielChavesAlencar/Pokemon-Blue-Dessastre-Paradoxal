"""Isolated JoiPlay compile-entry renderer, no emulator by itself.

The normal archive is never replaced here. The future installer owns both the
disposable compile directory and the transfer back to the final installation.
"""
from hashlib import sha256
import re
import zlib

from scripts.android.early_input import verify
from scripts.mapid_windows import runtime_prepare
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from qa.mapid_lab.android_integrated_script_bridge import entries

REQUEST = "Data/blue-mapid-android-integrated-build-request.txt"
RECEIPT = "Data/blue-mapid-android-integrated-compiled.txt"
ERROR = "Data/blue-mapid-android-integrated-compile-error.txt"
STAGE = "Data/blue-mapid-android-integrated-compile-stage.txt"
PREFIX = "BlueMapID-Android-Compile-"


def replace_once(s, old, new):
    if s.count(old)!=1:
        raise ValueError("compile entry does not match the pinned boundary")
    return s.replace(old,new)


def render(archive, ids, scope_digest, nonce):
    """Return the compiler archive and exact content of the pending request."""
    if not isinstance(nonce,str) or not re.fullmatch(r"[a-f0-9]{32}",nonce):
        raise ValueError("invalid disposable compile token")
    if not isinstance(scope_digest,str) or not re.fullmatch(r"[a-f0-9]{64}",scope_digest):
        raise ValueError("invalid expected source digest")
    verify(archive)
    work=runtime_prepare.inject(archive,nonce,physical_ids=ids)
    r=Marshal(work)
    scripts=r.read()
    mains=[x for x in scripts if x[1]==b"Main"]
    if len(mains)!=1 or r.i!=len(work):
        raise ValueError("missing exact compile archive")
    row=mains[0]
    original=zlib.decompress(row[2]).decode("utf-8")
    token=nonce+","+scope_digest
    folder=PREFIX+nonce
    guard=(f'File.file?("{REQUEST}") && File.binread("{REQUEST}") == "{token}" && '
           f'File.basename(Dir.pwd) == "{folder}"')
    early="    File.binwrite("+chr(34)+runtime_prepare.STAGE+chr(34)+", "+chr(34)+"plugins"+chr(34)+")"
    hook=(
        '    # MOBILE_MAPID_ISOLATED_COMPILE\n'
        f'    raise "Abra o Game.exe temporario indicado pelo atualizador Android" unless {guard}\n'
        '    $DEBUG = true\n'
        '    PluginManager.define_singleton_method(:pluginErrorMsg) do |plugin, script|\n'
        '      error = $!\n'
        f'      File.binwrite("{ERROR}", [error.class, error.message, plugin, script, *Array(error.backtrace).first(20)].join("\\n"))\n'
        '      exit! 1\n'
        '    end\n'
    )
    step=replace_once(original,early,hook+early)
    step=replace_once(step,f'ENV["BLUE_MAPID_SETUP_NONCE"] == "{nonce}"',guard)
    step=replace_once(step,f'File.binwrite("{runtime_prepare.RECEIPT}", "{nonce}," + counts.join(","))',
                     f'File.open("{RECEIPT}", "wbx") {{ |io| io.write("{token}," + counts.join(",")) }}')
    step=step.replace(runtime_prepare.ERROR,ERROR).replace(runtime_prepare.STAGE,STAGE)
    if "BLUE_MAPID_SETUP_NONCE" in step or runtime_prepare.RECEIPT in step:
        raise ValueError("Windows-only receipt leaked into Android compile source")
    row[2]=RubyString(zlib.compress(step.encode("utf-8")))
    result=b"\x04\x08"+dump(scripts)
    verify(result)
    before, after=entries(archive),entries(result)
    if len(before)!=len(after) or [a[1] for a,b in zip(before,after) if a!=b]!=[b"Main"]:
        raise ValueError("compile staging changed a non-Main script")
    if step.count(guard)!=2 or step.count(f'"{RECEIPT}"')!=1:
        raise ValueError("receipt can escape validated compile stage")
    return result,token.encode("ascii"),folder
