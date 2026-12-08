"""Exact v2 detached compiler-output contract; provenance remains external.

Embed render_output_attestation's Ruby only in the guarded Android compiler's
active success path, just before the separate plain completion marker. The
caller independently owns the immutable before inventory; never mint it from
an already-compiled selected workshop. No normal launcher, publication, maps,
shared files, personal profiles or save paths are authorized here.
"""
from hashlib import sha256
import json
from pathlib import Path

from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED, verify_output_family
from qa.mapid_lab.android_integrated_compile_boundary import ERROR, PREFIX, RECEIPT, REQUEST, STAGE
from qa.mapid_lab.android_integrated_compile_receipt import (
    CHANNEL, COUNTS, ENGINE_REQUEST, HEX, OUTPUT, OWNER, TOKEN, absent, canonical_json, directory,
    observe, record, require, valid_record,
)

V2 = 2
PAIR = frozenset(("Data/PkmnAnimations.rxdata","Data/move2anim.dat"))
MANDATORY = frozenset(STATIC_AUDITED - PAIR)
GEOGRAPHY_REQUIRED_CHANGE = frozenset(("Data/encounters.dat","Data/map_metadata.dat","Data/map_connections.dat"))
MAX_BYTES = 32_000_000
MAX_TOTAL = 96_000_000
MAX_RECEIPT = 8192


def valid_token(nonce, scope):
    require(type(nonce) is str and TOKEN.fullmatch(nonce) and type(scope) is str and HEX.fullmatch(scope),
            "invalid owned output token")


def validate_before(before):
    require(type(before) is dict and before.keys() == STATIC_AUDITED, "before inventory must use all exact 26 paths")
    for meta in before.values():
        if meta is not None:
            valid_record(meta,minimum=2,maximum=MAX_BYTES)
    require(all(before[p] is not None for p in PAIR), "stock animation pair needs private preimages")
    require(sum(meta["size"] for meta in before.values() if meta is not None) <= MAX_TOTAL,
            "before records exceed the output budget")
    return record(canonical_json(before))["sha256"]


def collect_private_before(root):
    """Capture exact preimages in the canonical, independently owned private stage."""
    with directory(Path(root)) as fd:
        before = {}
        for rel in sorted(STATIC_AUDITED):
            try:
                raw = observe(fd,rel,None,keep=True)
            except FileNotFoundError:
                before[rel] = None
            else:
                before[rel] = record(raw)
    validate_before(before)
    return before


def validate_contract(owner, after):
    """Check the exact prospective transition from independently owned before records."""
    require(type(owner) is dict and owner.get("channel") == CHANNEL, "wrong output owner")
    nonce, scope = owner.get("nonce"), owner.get("scope_digest")
    valid_token(nonce, scope)
    before = owner.get("before_outputs")
    former = validate_before(before)
    require(type(after) is dict and after.keys() ==
            {"schema","nonce","scope_digest","counts","before_outputs_sha256","files"} and
            type(after["schema"]) is int and after["schema"] == V2 and after["nonce"] == nonce and
            after["scope_digest"] == scope and after["before_outputs_sha256"] == former and
            type(after["counts"]) is list and all(type(v) is int for v in after["counts"]) and
            tuple(after["counts"]) == COUNTS, "output receipt does not match the owned build")
    files = after["files"]
    require(type(files) is dict and (files.keys() == MANDATORY or files.keys() == STATIC_AUDITED),
            "unexpected paths or half an animation pair in output receipt")
    for meta in files.values():
        valid_record(meta, minimum=2, maximum=MAX_BYTES)
    changed = frozenset(p for p,meta in files.items() if before[p] != meta)
    require(GEOGRAPHY_REQUIRED_CHANGE <= changed, "required geography outputs are only their private preimages")
    require((not PAIR <= files.keys()) or bool(PAIR & changed), "unchanged animation pair must not be listed")
    require(sum(v["size"] for v in files.values()) + sum(before[p]["size"] for p in PAIR - files.keys()) <= MAX_TOTAL,
            "owned output bytes exceed total budget")
    require(len(canonical_json(after)) <= MAX_RECEIPT, "output receipt exceeds canonical size limit")
    return changed


# Local-only SHA-256 for JoiPlay builds without a native Ruby digest extension.
# State and buffers are private to each instance. Input is always binary.
PORTABLE_SHA256_RUBY = r'''      make_sha256 = begin
        begin
          require "digest/sha2" unless defined?(Digest::SHA256)
          factory = -> { Digest::SHA256.new }
          factory.call
          factory
        rescue LoadError, NameError
          klass = Class.new do
            def initialize
              @h = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
              @k = %w[
                428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
                d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
                e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
                983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
                27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
                a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
                19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
                748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
              ].map { |value| value.to_i(16) }
              @pending = "".b
              @size = 0
              @finished = false
            end

            def ror(x, n)
              ((x >> n) | (x << (32 - n))) & 0xffffffff
            end

            def block(w)
              i = 16
              while i < 64
                x, y = w[i-15], w[i-2]
                w[i] = (w[i-16] + (ror(x,7)^ror(x,18)^(x>>3)) +
                       w[i-7] + (ror(y,17)^ror(y,19)^(y>>10))) & 0xffffffff
                i += 1
              end
              a,b,c,d,e,f,g,h = @h
              i = 0
              while i < 64
                t = (h + (ror(e,6)^ror(e,11)^ror(e,25)) + ((e&f)^((~e)&g)) + @k[i] + w[i]) & 0xffffffff
                u = ((ror(a,2)^ror(a,13)^ror(a,22)) + ((a&b)^(a&c)^(b&c))) & 0xffffffff
                a,b,c,d,e,f,g,h = (t+u)&0xffffffff,a,b,c,(d+t)&0xffffffff,e,f,g
                i += 1
              end
              [a,b,c,d,e,f,g,h].each_with_index { |v,j| @h[j] = (@h[j]+v) & 0xffffffff }
            end

            def update(input)
              raise "SHA-256 already finalized" if @finished
              @size += input.bytesize
              bytes = @pending + input.b
              i = 0
              while i + 64 <= bytes.bytesize
                block(bytes.byteslice(i,64).unpack("N16"))
                i += 64
              end
              @pending = bytes.byteslice(i,bytes.bytesize-i)
              self
            end

            def hexdigest
              unless @finished
                bits = @size * 8
                pad = "\x80".b + ("\x00".b * ((55 - @size) % 64)) + [bits >> 32,bits & 0xffffffff].pack("N2")
                update(pad)
                @finished = true
              end
              @h.pack("N8").unpack1("H*")
            end
          end
          -> { klass.new }
        end
      end
'''

def render_output_attestation(nonce, scope, before):
    """Return the small post-geography Ruby writer; no scans or Ruby deserialization."""
    valid_token(nonce, scope)
    former = validate_before(before)
    raw_before = canonical_json(before).decode("ascii")
    rb_before = json.dumps(raw_before, ensure_ascii=True)
    prior_literal = "{" + ",".join(
        json.dumps(rel) + "=>" + ("nil" if meta is None else
            '{"sha256"=>' + json.dumps(meta["sha256"]) + ',"size"=>' + str(meta["size"]) + "}")
        for rel, meta in sorted(before.items())) + "}"
    fixed_counts = repr(list(COUNTS))
    paths = " ".join(sorted(STATIC_AUDITED))
    pair = " ".join(sorted(PAIR))
    must_change = " ".join(sorted(GEOGRAPHY_REQUIRED_CHANGE))
    # The main guard checks and pins the workshop folder/request before
    # compiler execution. This isolates the only extra write (OUTPUT).
    return PORTABLE_SHA256_RUBY + f'''
      raise "invalid geography counts for output receipt" unless counts == {fixed_counts}
      prior = {prior_literal}
      raise "Android output preimages differ from owned SHA" unless make_sha256.call.update({rb_before}).hexdigest == "{former}"
      paths = %w[{paths}]
      pair = %w[{pair}]
      before_dir = File.lstat("Data")
      raise "Android output Data is indirect" unless before_dir.directory? && !before_dir.symlink?
      sig = ->(st) {{ [st.dev,st.ino,st.nlink,st.size,st.mtime,st.ctime] }}
      total = 0
      after = paths.to_h do |rel|
        st = File.lstat(rel)
        raise "Android output is indirect: #{{rel}}" unless st.file? && !st.symlink? && st.nlink == 1
        raise "Android output is outside size bound: #{{rel}}" unless st.size.between?(2,{MAX_BYTES})
        total += st.size
        raise "Android output total exceeds scope" if total > {MAX_TOTAL}
        sha = make_sha256.call
        File.open(rel,File::RDONLY | File::NOFOLLOW | File::NONBLOCK) do |io|
          raise "Android output inode changed: #{{rel}}" unless sig.call(io.stat) == sig.call(st)
          read = 0
          while (bytes = io.read(1048576))
            read += bytes.bytesize
            raise "Android output grew: #{{rel}}" if read > st.size
            sha.update(bytes)
          end
          raise "Android output changed: #{{rel}}" unless read == st.size && sig.call(io.stat) == sig.call(st)
        end
        raise "Android output path changed: #{{rel}}" unless sig.call(File.lstat(rel)) == sig.call(st)
        [rel,{{"sha256"=>sha.hexdigest,"size"=>st.size}}]
      end
      last_dir = File.lstat("Data")
      raise "Android output directory changed" unless last_dir.directory? && [last_dir.dev,last_dir.ino] == [before_dir.dev,before_dir.ino]
      required_changes = %w[{must_change}]
      raise "missing compiled geography changes" unless required_changes.all? {{ |rel| after[rel] != prior[rel] }}
      pair.each {{ |rel| after.delete(rel) }} if pair.all? {{ |rel| after[rel] == prior[rel] }}
      receipt = {{"before_outputs_sha256"=>"{former}","counts"=>counts,"files"=>after,"nonce"=>"{nonce}","schema"=>{V2},"scope_digest"=>"{scope}"}}
      # The receipt has only ASCII path/key/token strings, integer counts and
      # bounded file metadata. Reject anything outside this closed format.
      encode_receipt = lambda do |value|
        case value
        when Hash
          "{{" + value.keys.sort.map {{ |key| encode_receipt.call(key)+":"+encode_receipt.call(value.fetch(key)) }}.join(",") + "}}"
        when Array
          "[" + value.map {{ |entry| encode_receipt.call(entry) }}.join(",") + "]"
        when Integer
          value.to_s
        when String
          raise "noncanonical receipt string" unless value.match?(/\\A[A-Za-z0-9_.\\/-]+\\z/n)
          '"' + value + '"'
        when NilClass
          "null"
        else
          raise "unsupported receipt value"
        end
      end
      prior_blob = encode_receipt.call(prior)+"\\n"
      raise "compiled prior serialization differs" unless prior_blob == {rb_before}
      blob = encode_receipt.call(receipt)+"\\n"
      raise "Android canonical output receipt exceeded scope" if blob.bytesize > {MAX_RECEIPT}
      File.open("{OUTPUT}", "wbx") {{ |io| io.write(blob); io.flush; io.fsync }}
'''


def verify_output_attestation(root, expected_owner, expected_output):
    """Cross-check exact non-symlink bytes; never scan paths or run the engine.

    Keep existing Source/compiled geometry/cache binding and full transported
    file protections around this helper. It certifies protocol agreement and
    the data families only, not native platform/maker identity.
    """
    changed = validate_contract(expected_owner, expected_output)
    root = Path(root)
    nonce, scope = expected_owner["nonce"], expected_owner["scope_digest"]
    require(root.name == PREFIX+nonce, "wrong scoped compiler directory")
    before, files = expected_owner["before_outputs"], expected_output["files"]
    with directory(root) as fd:
        absent(fd, ENGINE_REQUEST)
        absent(fd, ERROR)
        for rel, raw in ((OWNER,canonical_json(expected_owner)), (OUTPUT,canonical_json(expected_output)),
                         (REQUEST,(nonce+","+scope).encode("ascii")), (STAGE,b"geography"),
                         (RECEIPT,(nonce+","+scope+","+",".join(map(str,COUNTS))).encode("ascii"))):
            observe(fd,rel,record(raw))
        for rel in sorted(files):
            raw = observe(fd,rel,files[rel],keep=True)
            verify_output_family(rel,raw)
        for rel in PAIR - files.keys():
            observe(fd,rel,before[rel])
    return {
        "compiler_output_contract_v2": True,
        "verified_outputs": sorted(files),
        "changed_against_private_before": sorted(changed),
        "verifies_native_play": False, "verifies_engine_provenance": False, "installable": False,
    }
