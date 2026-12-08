"""Hosted Ruby/Python interoperability using only disposable typed fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zlib

from qa.mapid_lab import android_compiler_output_receipt as v2
from qa.mapid_lab.android_compiler_output_types import DECLARED_DATA, STATIC_AUDITED
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, integer


NONCE, SCOPE = "a"*32, "b"*64


def symbol(text):
    raw = text.encode("ascii")
    return b":" + integer(len(raw)) + raw


def wrapped_array(name, attrs):
    return b"IC" + symbol(name) + b"[\0" + integer(len(attrs)) + b"".join(
        symbol(k) + v for k,v in attrs.items()
    )


def animations():
    slot = wrapped_array("PBAnimation", {"@name":serialize(b"fixture animation")[2:],"@array":b"[\0"})
    return b"\x04\x08" + wrapped_array("PBAnimations",{"@array":b"[" + integer(1) + slot,"@selected":b"i\0"})


def sample(rel, revision=1):
    if rel in DECLARED_DATA:
        classname = "GameData::"+DECLARED_DATA[rel]
        return serialize({1:RubyObject(classname,{"@id":1,"@qa_fixture":revision})},{classname})
    if rel == "Data/PkmnAnimations.rxdata":
        return animations()
    if rel == "Data/PluginScripts.rxdata":
        return serialize([[b"fixture group",b"1",[[b"Mobile.rb",zlib.compress(b"# synthetic, not a native plugin\n")]]]])
    if rel in ("Data/messages_core.dat","Data/messages_game.dat"):
        return serialize([[] for _ in range(31)])
    if rel == "Data/move2anim.dat":
        return serialize([{1:revision}, {}])
    if rel == "Data/map_connections.dat":
        return serialize([[1,b"E",0,revision+1,b"W",0]])
    return serialize([[revision]])


class CompilerV2Receipt(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="compiler-v2-typed-only-")
        self.addCleanup(work.cleanup)
        self.space = Path(work.name).resolve()
        self.root = self.space / (v2.PREFIX+NONCE)
        (self.root/"Data").mkdir(parents=True)
        readme = "Data/Fixture_Protected.rxdata"
        self.protected = {readme: b"arbitrary bytes outside explicit scope",
                          "Data/Game.rxdata": b"disposable synthetic save"}
        for p,blob in self.protected.items():
            (self.root/p).write_bytes(blob)
        before = {rel:v2.record(sample(rel)) for rel in STATIC_AUDITED}
        self.owner = {"schema":1,"channel":v2.CHANNEL,"nonce":NONCE,"scope_digest":SCOPE,
                      "before_outputs":before,"compiler":v2.record(b"placeholder for fixture, not native")}
        (self.root/v2.OWNER).write_bytes(v2.canonical_json(self.owner))
        (self.root/v2.REQUEST).write_bytes(f"{NONCE},{SCOPE}".encode("ascii"))
        (self.root/v2.STAGE).write_bytes(b"geography")
        for rel in STATIC_AUDITED:
            (self.root/rel).write_bytes(sample(rel,2 if rel in v2.GEOGRAPHY_REQUIRED_CHANGE else 1))

    def emit(self, *, success=True, ruby_prefix=""):
        script = ruby_prefix + "raise \"unexpected JSON in fixture\" if defined?(JSON)\n" + "counts = " + repr(list(v2.COUNTS)) + "\n" + v2.render_output_attestation(
            NONCE,SCOPE,self.owner["before_outputs"])
        script += "File.open(" + json.dumps(v2.RECEIPT) + ', "wbx") { |io| io.write("' + \
            ",".join([NONCE,SCOPE,*map(str,v2.COUNTS)]) + '") }\n'
        ruby = shutil.which("ruby")
        self.assertTrue(ruby,"system Ruby is required for writer/reader agreement")
        result = subprocess.run([ruby,"-e",script],cwd=self.root,capture_output=True,timeout=15)
        if success:
            self.assertEqual((result.returncode,result.stderr),(0,b""))
            blob = (self.root/v2.OUTPUT).read_bytes()
            document = json.loads(blob)
            self.assertEqual(blob,v2.canonical_json(document))
            return document
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/v2.OUTPUT).exists())
        self.assertFalse((self.root/v2.RECEIPT).exists())
        return result.stderr

    def verify(self,doc):
        return v2.verify_output_attestation(self.root,self.owner,doc)

    def test_ruby_and_python_agree_without_optional_animation_change(self):
        doc = self.emit()
        self.assertEqual(doc["files"].keys(),v2.MANDATORY)
        self.assertEqual(doc["before_outputs_sha256"],v2.validate_before(self.owner["before_outputs"]))
        observed = self.verify(doc)
        self.assertEqual(set(observed["changed_against_private_before"]),v2.GEOGRAPHY_REQUIRED_CHANGE)
        self.assertFalse(observed["verifies_native_play"] or observed["verifies_engine_provenance"] or observed["installable"])
        self.assertEqual(self.protected,{p:(self.root/p).read_bytes() for p in self.protected})

    def test_joiplay_digest_require_without_constant_preserves_full_receipt(self):
        no_digest = '''module Kernel
  alias_method :original_require, :require
  def require(name)
    return false if name == "digest" || name == "digest/sha2"
    original_require(name)
  end
end
raise "Digest must be absent" if defined?(Digest)
'''
        doc = self.emit(ruby_prefix=no_digest)
        self.assertEqual(self.verify(doc)["changed_against_private_before"],
                         sorted(v2.GEOGRAPHY_REQUIRED_CHANGE))

    def test_portable_digest_padding_and_streaming_match_python(self):
        from hashlib import sha256
        ruby = shutil.which("ruby")
        self.assertTrue(ruby)
        script = '''module Kernel
  def require(name)
    raise LoadError, name
  end
end
''' + v2.PORTABLE_SHA256_RUBY + '''
[0,1,55,56,63,64,65,119,120,127,128,129,1025].each do |size|
  h = make_sha256.call
  (0...size).map { |i| i % 256 }.each_slice(11) { |part| h.update(part.pack("C*")) }
  puts h.hexdigest
  raise "digest changed after finalizing" unless h.hexdigest == h.hexdigest
end
'''
        sizes = (0,1,55,56,63,64,65,119,120,127,128,129,1025)
        result = subprocess.run([ruby,"-e",script],capture_output=True,check=True,timeout=15)
        self.assertEqual(result.stdout.decode().splitlines(),
                         [sha256(bytes(i % 256 for i in range(n))).hexdigest() for n in sizes])

    def test_single_animation_byte_change_attests_both_files(self):
        changed = "Data/move2anim.dat"
        (self.root/changed).write_bytes(sample(changed,8))
        doc = self.emit()
        self.assertEqual(doc["files"].keys(),STATIC_AUDITED)
        allowed = self.verify(doc)
        self.assertIn(changed,allowed["changed_against_private_before"])
        self.assertNotIn("Data/PkmnAnimations.rxdata",allowed["changed_against_private_before"])
        bogus = deepcopy(doc)
        bogus["files"].pop(changed)
        with self.assertRaisesRegex(ValueError,"half an animation pair"):
            self.verify(bogus)

    def test_omitted_pair_must_still_match_its_genuine_preimages(self):
        doc = self.emit()
        rel = "Data/move2anim.dat"
        (self.root/rel).write_bytes(sample(rel,3))
        with self.assertRaisesRegex(ValueError,"attested file"):
            self.verify(doc)

    def test_unsafe_changed_tables_fail_even_with_a_real_producer_digest(self):
        # Writer may attest bytes, but the reader must not treat those bytes
        # as valid compiled data just because they have a hash.
        (self.root/"Data/types.dat").write_bytes(serialize([7]))
        doc = self.emit()
        with self.assertRaisesRegex(ValueError,"wrong GameData::Type"):
            self.verify(doc)

    def test_arbitrary_extras_and_redeclared_ownership_refused(self):
        doc = self.emit()
        for rel in ("Data/Map2000.rxdata","Data/Tilesets.rxdata","Data/Game.rxdata",
                    "PBS/trainers.txt","Data/shadow_pokemon.dat","Data/new_file.dat"):
            hypothetical = deepcopy(doc)
            hypothetical["files"][rel] = v2.record(b"not in the exact supplier table")
            with self.assertRaisesRegex(ValueError,"unexpected paths"):
                self.verify(hypothetical)
        changed = deepcopy(self.owner)
        changed["before_outputs"]["Data/types.dat"]=v2.record(sample("Data/types.dat",9))
        with self.assertRaisesRegex(ValueError,"does not match the owned build"):
            v2.validate_contract(changed,doc)

    def test_missing_required_change_or_link_has_no_sidecar(self):
        rel = "Data/map_metadata.dat"
        target = self.root/rel
        target.write_bytes(sample(rel))
        self.assertIn(b"missing compiled geography changes",self.emit(success=False))
        outside = self.space/"inert-source"
        outside.write_bytes(sample(rel,2))
        target.unlink()
        target.symlink_to(outside)
        self.assertIn(b"indirect",self.emit(success=False))
        self.assertEqual(outside.read_bytes(),sample(rel,2))

    def test_private_before_collection_scans_only_named_regular_files(self):
        private = self.space/"private"
        (private/"Data").mkdir(parents=True)
        for rel in STATIC_AUDITED:
            (private/rel).write_bytes(sample(rel))
        (private/"Data/Game.rxdata").symlink_to(self.root/"Data/Game.rxdata")
        self.assertEqual(v2.collect_private_before(private),self.owner["before_outputs"])
        protected = private/"Data/types.dat"
        protected.unlink()
        protected.symlink_to(self.root/"Data/types.dat")
        with self.assertRaises(OSError):
            v2.collect_private_before(private)

    def test_markers_and_source_before_bind_are_not_optional(self):
        doc = self.emit()
        plain=(self.root/v2.RECEIPT).read_bytes()
        (self.root/v2.RECEIPT).unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify(doc)
        (self.root/v2.RECEIPT).write_bytes(plain)
        (self.root/v2.ENGINE_REQUEST).write_bytes(b"compile")
        with self.assertRaisesRegex(ValueError,"unfinished compile marker"):
            self.verify(doc)
        with self.assertRaisesRegex(ValueError,"all exact 26 paths"):
            v2.render_output_attestation(NONCE,SCOPE,{})
