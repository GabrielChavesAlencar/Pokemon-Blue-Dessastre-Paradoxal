"""Scoped pre-compiler guard: preserve attested ConditionalSOS without editing a plugin."""
import zlib

from qa.mapid_lab.android_integrated_compile_boundary import REQUEST
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_anchored_directory import ruby_identity
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

MARKER="# BLUE_MAPID_SOS_TRIPLES_V1"
FLAG="blue_mapid_preserve_sos_triples"


def render_guard(nonce):
    exact=ruby_identity(nonce)
    return f"""    {MARKER}
    if {exact}
      raise "MapID SOS: compilador DBK ausente" unless Compiler.respond_to?(:modify_pbs_file_contents_before_compiling, true) &&
        GameData::Species.respond_to?(:schema)
      species_filter = Module.new do
        define_method(:schema) do |*args|
          out=super(*args)
          Thread.current[:{FLAG}] ? out.reject {{ |key, _| key == "ConditionalSOS" }} : out
        end
      end
      compile_filter = Module.new do
        define_method(:modify_pbs_file_contents_before_compiling) do |*args|
          thread=Thread.current
          prior=thread[:{FLAG}]
          thread[:{FLAG}]=true
          begin
            super(*args)
          ensure
            thread[:{FLAG}]=prior
          end
        end
      end
      GameData::Species.singleton_class.prepend(species_filter)
      Compiler.singleton_class.prepend(compile_filter)
    end
"""


def patch_anchored_archive(raw,nonce):
    """Change only the authenticated archived Main and only after plugins loaded."""
    stream=Marshal(raw)
    rows=stream.read()
    mains=[r for r in rows if r[1]==b"Main"]
    if len(mains)!=1 or stream.i!=len(raw):
        raise ValueError("missing exact archived Main")
    old=zlib.decompress(mains[0][2]).decode("utf-8")
    point="    Compiler.main"
    active=ruby_identity(nonce)
    data_request='File.binread("'+REQUEST+'")'
    if (old.count(point)!=1 or old.count(active)!=2 or old.count(data_request)!=2 or
        old.count("PluginManager.runPlugins")!=1 or old.index("PluginManager.runPlugins")>old.index(point) or
        MARKER in old):
        raise ValueError("Android compiler is not the exact anchored archive")
    hook=render_guard(nonce)
    new=old.replace(point,hook+point,1)
    if new.count(MARKER)!=1 or new.replace(hook,"",1)!=old:
        raise ValueError("SOS guard edits outside pre-compiler startup")
    mains[0][2]=RubyString(zlib.compress(new.encode("utf-8")))
    patched=b"\x04\x08"+dump(rows)
    left,right=entries(raw),entries(patched)
    if len(left)!=len(right) or [a[1] for a,b in zip(left,right) if a!=b]!=[b"Main"]:
        raise ValueError("unexpected archived code changes")
    return patched
