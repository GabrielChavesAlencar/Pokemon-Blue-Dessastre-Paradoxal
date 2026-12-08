"""Use bounded, repeated native reads for compiled output on Android shared storage."""
import zlib

from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, record, require, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER=b"# BLUE_MAPID_ANDROID_STABLE_OUTPUT_READ"
OLD='''        sha = make_sha256.call
        File.open(rel,File::RDONLY | File::NOFOLLOW | File::NONBLOCK) do |io|
          raise "Android output inode changed: #{rel}" unless sig.call(io.stat) == sig.call(st)
          read = 0
          while (bytes = io.read(1048576))
            read += bytes.bytesize
            raise "Android output grew: #{rel}" if read > st.size
            sha.update(bytes)
          end
          raise "Android output changed: #{rel}" unless read == st.size && sig.call(io.stat) == sig.call(st)
        end
        raise "Android output path changed: #{rel}" unless sig.call(File.lstat(rel)) == sig.call(st)
        [rel,{"sha256"=>sha.hexdigest,"size"=>st.size}]
'''
REPLACEMENT='''        # BLUE_MAPID_ANDROID_STABLE_OUTPUT_READ
        identity = lambda do |current|
          raise "Android output is not a direct regular file: #{rel}" unless
            current.file? && !current.symlink? && current.nlink == 1
          [current.dev,current.ino,current.nlink,current.size]
        end
        key = identity.call(st)
        read_digest = lambda do
          hash = make_sha256.call
          File.open(rel,File::RDONLY | File::NOFOLLOW | File::NONBLOCK) do |io|
            raise "Android output inode changed: #{rel}" unless identity.call(io.stat) == key
            left = st.size
            while left > 0
              want = [65536,left].min
              bytes = io.read(want)
              raise "Android output was truncated: #{rel}" unless bytes &&
                bytes.bytesize > 0 && bytes.bytesize <= want
              left -= bytes.bytesize
              hash.update(bytes)
            end
            extra = io.read(1)
            raise "Android output grew: #{rel}" unless extra.nil? || extra.empty?
            raise "Android output identity changed: #{rel}" unless identity.call(io.stat) == key
          end
          raise "Android output path changed: #{rel}" unless identity.call(File.lstat(rel)) == key
          hash.hexdigest
        end
        first = read_digest.call
        second = read_digest.call
        raise "Android output digests disagree: #{rel}" unless first == second
        [rel,{"sha256"=>second,"size"=>st.size}]
'''


def patch_stable_output(source, owner, raw):
    """Replace only the exact read block, keeping the receipt and native guards."""
    validate_owner(source,owner)
    require(type(raw) is bytes and len(raw)<=MAX_RUBY and owner["schema"]==2 and
            record(raw)==owner["compiler"], "unowned Android compiler archive")
    validate_compiler_archive(raw,owner)
    prior=entries(raw)
    main=next(row[2] for row in prior if row[1]==b"Main")
    old=OLD.encode("utf-8")
    require(MARKER not in main and main.count(old)==1 and
            main.count(b"# BLUE_MAPID_ANDROID_EXACT_REGIONAL_PBS")==1 and
            main.count(b"# BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1")==1,
            "the native regional compiler and original read block are required")
    reader=Marshal(raw)
    rows=reader.read()
    require(reader.i==len(raw),"trailing Android archive data")
    row=next(row for row in rows if row[1]==b"Main")
    row[2]=RubyString(zlib.compress(main.replace(old,REPLACEMENT.encode("utf-8"),1)))
    new=b"\x04\x08"+dump(rows)
    current=entries(new)
    require(len(prior)==len(current) and [a[1] for a,b in zip(prior,current) if a!=b]==[b"Main"],
            "stable read patch changed unrelated scripts")
    next_owner=dict(owner,compiler=record(new))
    validate_owner(source,next_owner)
    validate_compiler_archive(new,next_owner)
    return next_owner,new
