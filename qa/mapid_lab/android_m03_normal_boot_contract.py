"""Rehearse a normal MapID boot archive in memory, without exporting it.

The exact stock Main and UI are kept. Exercise only the save-path guard under
host Ruby; do not run Main, open any save contents, or arm the QA installer.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from android_m03_empty_plugin_runtime import ANCHOR, EMPTY_GUARD, PIN, SECTION, control
from android_m03_inert_observer_assembly import compile_check, rows_
from android_m03_pinned_save_bind import OLD, SAVE_SECTION, SECTION_SHA
from windows_boot import RubyString, SCRIPT_SHA, dump, need

LABEL = b"Blue MapID Android save profile guard"
PREFIX = "BlueMapID-Android-Preview-"
NAMES = {"Game.rxdata", "Game.rxdata.bak"}

def checksum(raw):
    return hashlib.sha256(raw).hexdigest()

def guard(root, nonce):
    need(re.fullmatch(r"[0-9a-f]{24}", nonce) and
         Path(root).is_absolute() and Path(root).as_posix() == root and
         Path(root).name == PREFIX + nonce and
         re.fullmatch(r"/[A-Za-z0-9._/-]+", root), "invalid preview root")
    return r'''
module BlueMapIDAndroidProfile
  class Refused < StandardError; end
  ROOT = __ROOT__
  OWNER = __OWNER__
  def self.need!(condition)
    raise Refused, "unsafe MapID preview profile" unless condition
  end
  def self.directory!(path)
    need!(File.lstat(path).directory? && File.realpath(path) == path)
  end
  def self.slot!
    need!(File.realpath(".") == ROOT)
    directory!(ROOT)
    marker = File.join(ROOT, "mapid-preview-owner")
    st = File.lstat(marker)
    need!(st.file? && st.nlink == 1 && File.realpath(marker) == marker &&
      st.size == OWNER.bytesize && File.binread(marker, OWNER.bytesize + 1) == OWNER)
    plugins = File.join(ROOT, "Plugins")
    directory!(plugins)
    need!(Dir.children(plugins).empty?)
    ["Data/PluginScripts.rxdata", "Game.rgssad", "preload.rb"].each do |rel|
      begin
        File.lstat(File.join(ROOT, rel))
        need!(false)
      rescue Errno::ENOENT
        # No alternate scripts are allowed.
      end
    end
    saves = File.join(ROOT, "MapID-Preview-Saves")
    directory!(saves)
    Dir.children(saves).each do |name|
      need!(["Game.rxdata", "Game.rxdata.bak"].include?(name))
      path = File.join(saves, name)
      st = File.lstat(path)
      need!(st.file? && st.nlink == 1 && File.realpath(path) == path)
    end
    File.join(saves, "Game.rxdata").freeze
  rescue SystemCallError, ArgumentError
    raise Refused, "MapID preview profile unavailable"
  end
end
'''.replace("__ROOT__", json.dumps(root)).replace("__OWNER__", json.dumps(nonce + "\n")).encode("ascii")

def build(stock, source, *, host_ruby=True):
    need(checksum(stock) == SCRIPT_SHA, "unexpected stock script archive")
    rows = rows_(stock)
    need(all(r[1] != LABEL for r in rows), "duplicate preview guard")
    save, = [r for r in rows if r[:2] == [SAVE_SECTION, b"SaveData"]]
    plugin, = [r for r in rows if r[:2] == [SECTION, b"PluginManager"]]
    original_save, original_plugin = zlib.decompress(save[2]), zlib.decompress(plugin[2])
    need(checksum(original_save) == SECTION_SHA and original_save.count(OLD) == 1,
         "SaveData source anchor changed")
    need(checksum(original_plugin) == PIN and original_plugin.count(ANCHOR) == 1,
         "PluginManager source anchor changed")
    # The stock path is patched once. The rest (save IO, load, backup and UI)
    # remains stock. No QA observer, pinned save hashes, or per-mode boot swaps.
    binding = b"  FILE_PATH = BlueMapIDAndroidProfile.slot!"
    patched = original_save.replace(OLD, binding, 1)
    need(patched.replace(binding, OLD, 1) == original_save and b"System.data_directory" not in patched,
         "unexpected deviation in save code")
    amended = original_plugin.replace(ANCHOR, ANCHOR + EMPTY_GUARD, 1)
    if host_ruby:
        compile_check(source + b"\nBlueMapIDAndroidProfile.slot!\n")
        compile_check(patched)
        control(amended)
    replacements = {SAVE_SECTION: patched, SECTION: amended}
    early = source + b"\nBlueMapIDAndroidProfile.slot!\n"
    ident = max(row[0] for row in rows) + 1
    row0 = [ident, RubyString(LABEL), RubyString(zlib.compress(early))]
    out = b"\x04\x08" + dump([row0] + [
        [row[0], row[1], RubyString(zlib.compress(replacements[row[0]]))]
        if row[0] in replacements else row for row in rows
    ])
    final = rows_(out)
    need(final[0] == row0 and [r[:2] for r in final[1:]] == [r[:2] for r in rows],
         "unexpected archive identities")
    need({a[0] for a, b in zip(rows, final[1:]) if a != b} == set(replacements),
         "unexpected base changes; keep original Main and both UI sections")
    return out

def proof(stock):
    nonce = "b8" * 12
    with TemporaryDirectory(prefix="mapid-normal-boot-") as tmp:
        parent = Path(tmp).resolve()
        root = parent / (PREFIX + nonce)
        root.mkdir()
        for folder in ("MapID-Preview-Saves", "Plugins", "Data"):
            (root / folder).mkdir()
        marker = root / "mapid-preview-owner"
        marker.write_text(nonce + "\n", encoding="ascii")
        android_root = "/storage/emulated/0/Download/" + PREFIX + nonce
        out = build(stock, guard(android_root, nonce))
        need(out == build(stock, guard(android_root, nonce), host_ruby=False),
             "Termux-only archive differs from host-Ruby-verified bytes")
        need(out != stock, "candidate archive is indistinguishable from stock")
        path = root / "MapID-Preview-Saves" / "Game.rxdata"
        code = guard(root.as_posix(), nonce) + b"\nputs BlueMapIDAndroidProfile.slot!\n"
        def check(expect, cwd=root):
            checked = subprocess.run(["ruby"], input=code, cwd=cwd, capture_output=True, timeout=10)
            if expect:
                need(checked.returncode == 0 and checked.stdout.decode().strip() == str(path) and
                     not checked.stderr, "valid test profile refused")
            else:
                need(checked.returncode != 0 and not checked.stdout and b"Refused" in checked.stderr,
                     "unsafe profile accepted")
        check(True)
        need(not path.exists(), "guard wrote a save")
        fake = b"never loaded: synthetic file"
        for name in NAMES:
            path.with_name(name).write_bytes(fake)
        check(True)
        need(all(path.with_name(name).read_bytes() == fake for name in NAMES), "guard altered slot")
        check(False, parent)
        for unexpected in ("Plugins/foreign.rb", "Data/PluginScripts.rxdata", "Game.rgssad",
                           "preload.rb", "MapID-Preview-Saves/File A.rxdata"):
            p = root / unexpected
            p.write_bytes(fake)
            check(False)
            p.unlink()
        marker.write_text("other\n", encoding="ascii")
        check(False)
        marker.write_text(nonce + "\n", encoding="ascii")
        path.unlink()
        outside = parent / "unowned"
        outside.write_bytes(fake)
        path.symlink_to(outside)
        check(False)
        path.unlink()
        path.hardlink_to(outside)
        check(False)
        need(outside.read_bytes() == fake, "guard touched outside slot")
    print("M03_NORMAL_BOOT_CONTRACT_OK stock_main=true ui_hooks=0 alternate_profile=true positive=2 negative=9 archive_exported=false native=false portable_bytes_match=true")

if __name__ == "__main__":
    proof(Path(sys.argv[1]).read_bytes())
