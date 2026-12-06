"""Only for the exact supervised plugin-free Android test archive."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import zlib

from android_m03_inert_observer_assembly import compile_check, rows_
from android_m03_supervised_archive import LABEL, prepare
from windows_boot import RubyString, SCRIPT_SHA, dump, need

SECTION = 941446
PIN = "d91af25b3a44b94fddff49e68f23e743a75bdc46e053ae7c72713f5b07335f77"
ANCHOR = b"    order, plugins = self.getPluginOrder\r\n"
EMPTY_GUARD = b"    return if order == [] && plugins == {}\r\n"


def patch(stock, image):
    need(sha256(stock).hexdigest() == SCRIPT_SHA, "wrong original archive")
    baseline, candidate = rows_(stock), rows_(image)
    need(candidate[0][1] == LABEL and len(candidate) == len(baseline) + 1
         and [r[:2] for r in candidate[1:]] == [r[:2] for r in baseline], "wrong archive layout")
    for label in (b"Main", b"PluginManager"):
        need(next(r for r in candidate if r[1] == label) == next(r for r in baseline if r[1] == label),
             "wrong Main or PluginManager")
    guard = zlib.decompress(candidate[0][2])
    need(b'File.realpath(".") == root' in guard and b'Data/PluginScripts.rxdata' in guard
         and b'Game.rgssad' in guard and b'preload.rb' in guard and b'Dir.children(plugins).empty?' in guard,
         "missing supervised plugin-free guards")
    indices = [i for i,r in enumerate(candidate) if r[:2] == [SECTION, b"PluginManager"]]
    need(len(indices) == 1, "ambiguous PluginManager")
    i = indices[0]
    source = zlib.decompress(candidate[i][2])
    need(sha256(source).hexdigest() == PIN and source.count(ANCHOR) == 1, "PluginManager pin changed")
    amended = source.replace(ANCHOR, ANCHOR + EMPTY_GUARD)
    candidate[i][2] = RubyString(zlib.compress(amended))
    out = b"\x04\x08" + dump(candidate)
    checked = rows_(out)
    need([j for j,(x,y) in enumerate(zip(checked, rows_(image))) if x != y] == [i],
         "unexpected changes")
    return out, amended


def control(source):
    compile_check(source)
    head = b"  def self.runPlugins\r\n"
    start = source.index(head)
    end = source.index(b"\r\n  end\r\n", start) + len(b"\r\n  end\r\n")
    body = source[start:end]
    pre = b"""module Console
  def self.echo_h1(*) end
  def self.echoln_li(*) end
  def self.echoln_li_done(*) end
end
module PluginManager
  def self.getPluginOrder
    ENV["M03_CASE"] == "empty" ? [[], {}] : [["fixture"], {"fixture" => {}}]
  end
  def self.needCompiling?(*)
    raise "empty entered cache pipeline" if ENV["M03_CASE"] == "empty"
    false
  end
  def self.load_data(path)
    raise "wrong cache name" unless path == "Data/PluginScripts.rxdata"
    raise "empty attempted to load" if ENV["M03_CASE"] == "empty"
    puts "CACHE_LOOKUP_PRESERVED"
    []
  end
"""
    for case, expected in [("empty", b""), ("nonempty", b"CACHE_LOOKUP_PRESERVED\n")]:
        r = subprocess.run(["ruby"], input=pre+body+b"end\nPluginManager.runPlugins\n",
                           env={"M03_CASE":case}, capture_output=True, timeout=10)
        need(r.returncode == 0 and r.stdout == expected and not r.stderr, repr(r.stderr))


if __name__ == "__main__":
    base = Path(__file__).parent
    stock = Path(sys.argv[1]).read_bytes()
    helper = (base/"android_m03_explicit_save_root.rb").read_bytes()
    observer = (base/"android_m03_explicit_observer.rb").read_bytes()
    for m, boot, digest in (("new", "22"*12, None), ("continue", "33"*12, "44"*32)):
        _, amended = patch(stock, prepare(stock, helper, observer, "11"*12, boot, m, digest))
        control(amended)
    print("MAPID_M03_EMPTY_PLUGIN_COMPOSED_OK modes=2 branches=2 native=false gameplay=false")
