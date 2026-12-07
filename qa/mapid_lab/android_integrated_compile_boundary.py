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


OUTPUTS = "Data/blue-mapid-android-integrated-compile-outputs.json"
COMPILED_FILES = ("Data/PluginScripts.rxdata", "Data/map_metadata.dat", "Data/map_connections.dat")


def output_ruby(nonce, digest):
    """Capture exact resulting bytes, before the final compiler receipt exists."""
    if not re.fullmatch(r"[a-f0-9]{32}",nonce) or not re.fullmatch(r"[a-f0-9]{64}",digest):
        raise ValueError("invalid exact compile token")
    paths = ", ".join('"'+path+'"' for path in COMPILED_FILES)
    return f'''      require "digest"
      require "json"
      android_outputs = [{paths}].sort.to_h do |name|
        raise "compiled output is absent or indirect: #{{name}}" unless File.file?(name) && !File.symlink?(name)
        size = File.size(name)
        raise "compiled output size is outside its allowed range: #{{name}}" unless size >= 2 && size <= 128 * 1024 * 1024
        [name, {{"sha256"=>Digest::SHA256.file(name).hexdigest,"size"=>size}}]
      end
      android_receipt = {{"counts"=>counts,"files"=>android_outputs,"nonce"=>"{nonce}","schema"=>1,"scope_digest"=>"{digest}"}}
      File.open("{OUTPUTS}", "wbx") {{ |io| io.write(JSON.generate(android_receipt,ascii_only: true)+"\\n"); io.flush; io.fsync }}
'''


def handoff_ruby(nonce, scope):
    """Validate only the canonical five-field transport envelope, without Ruby JSON."""
    if not re.fullmatch(r"[a-f0-9]{32}", nonce) or not re.fullmatch(r"[a-f0-9]{64}", scope):
        raise ValueError("invalid exact handoff token")
    return (
        '    android_mapid_verified_handoff = begin\n'
        '      path = "Data/blue-mapid-android-integrated-handoff.json"\n'
        '      raw = File.file?(path) && !File.symlink?(path) ? File.binread(path, 513) : nil\n'
        '      shape = /\\A\\{"file_count":([1-9][0-9]{3,4}),"nonce":"' + nonce +
        '","schema":1,"scope_digest":"' + scope + '","transport_sha256":"[0-9a-f]{64}"\\}\\n\\z/n\n'
        '      matched = raw && raw.bytesize <= 512 ? shape.match(raw) : nil\n'
        '      !matched.nil? && matched[1].to_i.between?(1019, 65536)\n'
        '    rescue SystemCallError\n'
        '      false\n'
        '    end\n'
    )


def render(archive, ids, scope_digest, nonce, *, before_outputs=None):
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
    guard += ' && android_mapid_verified_handoff'
    handoff_setup=handoff_ruby(nonce, scope_digest)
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
    step=replace_once(original,early,handoff_setup+hook+early)
    step=replace_once(step,f'ENV["BLUE_MAPID_SETUP_NONCE"] == "{nonce}"',guard)
    step=replace_once(step,f'File.binwrite("{runtime_prepare.RECEIPT}", "{nonce}," + counts.join(","))',
                     f'File.open("{RECEIPT}", "wbx") {{ |io| io.write("{token}," + counts.join(",")) }}')
    proof_line=f'      File.open("{RECEIPT}", "wbx") {{ |io| io.write("{token}," + counts.join(",")) }}'
    if before_outputs is None:
        emitter = output_ruby(nonce, scope_digest)
    else:
        from qa.mapid_lab.android_compiler_output_receipt import render_output_attestation
        emitter = render_output_attestation(nonce, scope_digest, before_outputs)
    step=replace_once(step,proof_line,emitter+proof_line)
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
