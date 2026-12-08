"""Exact regional PBS inventory for a disposable Android native compile.

The existing launch guard must run before this wrapper and the geography
receipt after its assertion. Nothing here launches, edits a PBS file, or
declares a playability result.
"""
import json

from qa.mapid_lab.android_compiler_output_receipt import PORTABLE_SHA256_RUBY
from qa.mapid_lab.android_integrated_compile_receipt import require, valid_record

REQUIRED = {
    "TownMap": ("town_map", ("town_map.txt",)),
    "Connection": ("map_connections", ("map_connections.txt", "map_connections_kanto.txt")),
    "Encounter": ("encounters", ("encounters.txt", "encounters_kanto.txt")),
    "TrainerType": ("trainer_types", ("trainer_types.txt", "trainer_types_kanto.txt")),
    "Trainer": ("trainers", ("trainers.txt", "trainers_kanto.txt")),
    "Metadata": ("metadata", ("metadata.txt",)),
    "MapMetadata": ("map_metadata", ("map_metadata.txt", "map_metadata_kanto.txt")),
}
PATHS = frozenset("PBS/" + leaf for _, names in REQUIRED.values() for leaf in names)


def render_regional_inputs(records):
    """Return code before native Compiler.main and a postcondition for it.

    The records must be captured from the verified private source transport,
    never regenerated from the mutable public compile directory.
    """
    require(type(records) is dict and records.keys() == PATHS,
            "regional PBS inventory must bind exactly the projected and Kanto sources")
    for rec in records.values():
        valid_record(rec, minimum=0, maximum=8_000_000)
    require(sum(r["size"] for r in records.values()) <= 24_000_000, "regional PBS input exceeds budget")
    literal = "{" + ",".join(
        f":{key}=>[{json.dumps(base)},[" + ",".join(
            f"[{json.dumps('PBS/'+leaf)},{records['PBS/'+leaf]['size']},"
            f"{json.dumps(records['PBS/'+leaf]['sha256'])}]" for leaf in names
        ) + "]]" for key, (base, names) in REQUIRED.items()
    ) + "}"
    pre = PORTABLE_SHA256_RUBY + f'''    # BLUE_MAPID_ANDROID_EXACT_REGIONAL_PBS
    expected_regional = {literal}
    regional_compile_active = true
    regional_check = lambda do
      expected_regional.each_value do |_, rows|
        rows.each do |path, size, digest|
          st = File.lstat(path)
          raise "regional PBS source is indirect or changed: #{{path}}" unless st.file? && !st.symlink? &&
            st.nlink == 1 && st.size == size
          raw = File.binread(path, size+1)
          final = File.lstat(path)
          raise "regional PBS source does not match owned content: #{{path}}" unless
            raw.bytesize == size && make_sha256.call.update(raw).hexdigest == digest &&
            [st.dev,st.ino,st.size,st.mtime,st.ctime] == [final.dev,final.ino,final.size,final.mtime,final.ctime]
        end
      end
    end
    regional_check.call
    regional_used = false
    regional_proven = false
    regional_wrapper = Module.new do
      define_method(:get_all_pbs_files_to_compile) do
        discovered = super()
        if regional_compile_active
          expected_regional.each do |type, (base, rows)|
            names = rows.map(&:first)
            entry = discovered.fetch(type)
            raise "regional PBS family changed: #{{type}}" unless entry[0] == base
            paths = entry[1] || []
            raise "duplicate PBS sources in native compiler: #{{type}}" unless paths.is_a?(Array) && paths.uniq==paths
            # Retain every other Essentials/Gen9 suffix. Only these exact
            # approved files may compensate for incomplete Android listing.
            discovered[type] = [base, names + (paths - names)]
          end
        end
        discovered
      end
      define_method(:compile_pbs_files) do
        if regional_compile_active
          regional_check.call
          regional_used = true
        end
        super()
      end
      define_method(:compile_all) do |must_compile|
        return super(must_compile) unless regional_compile_active
        raise "regional native compiler called twice" if regional_proven
        result = super(true)
        raise "native compiler skipped PBS bodies" unless regional_used
        regional_proven = true
        result
      end
    end
    Compiler.singleton_class.prepend(regional_wrapper)
'''
    post = '''    raise "regional PBS native compiler did not finish" unless regional_proven
    regional_compile_active = false
'''
    return pre, post
