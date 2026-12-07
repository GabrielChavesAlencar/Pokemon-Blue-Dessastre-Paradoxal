"""Do not repeat the optional DBK merge after mounting its verified output."""
import zlib
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_sos_archive_guard import patch_anchored_archive,render_guard
from qa.mapid_lab.android_joiplay_anchored_directory import ruby_identity
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump


def seal_merged_archive(raw,nonce):
    exact=patch_anchored_archive(raw,nonce)
    reader=Marshal(exact)
    rows=reader.read()
    main=next(row for row in rows if row[1]==b"Main")
    old=zlib.decompress(main[2]).decode("utf-8")
    before=render_guard(nonce)
    if old.count(before)!=1:
        raise ValueError("precompiler merge seal is not exact")
    guard=f"""    # BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1
    if {ruby_identity(nonce)}
      raise "MapID SOS: compilador DBK ausente" unless Compiler.respond_to?(:modify_pbs_file_contents_before_compiling, true)
      already_merged = Module.new do
        define_method(:modify_pbs_file_contents_before_compiling) {{ nil }}
      end
      Compiler.singleton_class.prepend(already_merged)
    end
"""
    main[2]=RubyString(zlib.compress(old.replace(before,guard,1).encode("utf-8")))
    out=b"\x04\x08"+dump(rows)
    a,b=entries(raw),entries(out)
    if len(a)!=len(b) or [left[1] for left,right in zip(a,b) if left!=right]!=[b"Main"]:
        raise ValueError("precompiler seal modified unrelated Ruby entries")
    return out
