"""Native Ruby reader contract with simulated Android short/bad reads."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_native_stable_output import REPLACEMENT


class TestStableNativeOutput(unittest.TestCase):
    def run_reader(self,mode):
        data=bytes(range(256))*6717
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"messages_game.dat"
            f.write_bytes(data)
            driver=r'''require "digest"
            make_sha256 = -> { Digest::SHA256.new }
            rel = ARGV.fetch(0)
            mode = ARGV.fetch(1)
            st = File.lstat(rel)
            opens = 0
            original = File.method(:open)
            File.define_singleton_method(:open) do |path, flags, &block|
              original.call(path,flags) do |fd|
                opens += 1
                if opens == 2 && mode == "mutate"
                  original.call(path,"r+b") { |out| out.write("z"); out.flush }
                end
                native = fd.method(:read)
                fd.define_singleton_method(:read) do |n|
                  raise "request too large" if n > 65536
                  return nil if mode == "truncated"
                  if mode == "short"
                    native.call([n,7013].min)
                  else
                    native.call(n)
                  end
                end
                block.call(fd)
              end
            end
            result = begin
'''+REPLACEMENT+r'''end
            puts result[1].fetch("sha256")
'''
            r=subprocess.run(["ruby","-e",driver,str(f),mode],capture_output=True,timeout=20)
            return r,sha256(data).hexdigest()

    def test_short_reads_over_one_megabyte_keep_exact_digest(self):
        r,expected=self.run_reader("short")
        self.assertEqual((r.returncode,r.stdout.decode().strip(),r.stderr),(0,expected,b""))

    def test_early_eof_and_same_size_mutation_rejected(self):
        for mode,expected in (("truncated",b"was truncated"),("mutate",b"digests disagree")):
            r,_=self.run_reader(mode)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(expected,r.stderr)

    def test_symlink_rejected_without_opening_the_target(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"inert.dat"
            target.write_bytes(b"safe")
            pointer=Path(d)/"messages_game.dat"
            pointer.symlink_to(target)
            driver='rel=ARGV[0]; st=File.lstat(rel); make_sha256=-> {raise "unexpected hash"}\n'
            r=subprocess.run(["ruby","-e",driver+REPLACEMENT,str(pointer)],capture_output=True,timeout=20)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b"not a direct regular file",r.stderr)
