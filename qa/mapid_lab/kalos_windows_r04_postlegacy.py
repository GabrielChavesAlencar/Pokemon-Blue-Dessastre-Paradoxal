"""Preserve the native Windows opening mount; insert one detached, post-legacy admission hook.

Not called by the installer. This adapter has no write, publication or save path.
The separate R04 action may only be bound after a complete runtime plan is produced.
"""
import re
import zlib

from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

CALL = '      BlueMapIDCompileGeography.mount_kalos("Data/blue-mapid-ib04k-overlay").fetch("doors").size'
LEGACY = '      raise "unexpected compiled regions" unless counts == [42,2,2,1,20]'
ELM = '      BlueMapIDCompileGeography.compile_elm_start("Data/blue-mapid-elm-metadata.txt")'
POST = '''      load "Data/blue-mapid-kalos-r04-admission.rb"
      BlueMapIDKalosR04Admission.verify!(counts)
'''


def read_archive(raw):
    mar = Marshal(raw)
    rows = mar.read()
    if type(rows) is not list or mar.i != len(raw) or len([r for r in rows if r[1]==b"Main"]) != 1:
        raise ValueError("Expected a complete script archive with one Main")
    return rows


def bind_post_legacy_r04(raw, *, nonce):
    if type(nonce) is not str or not re.fullmatch("[0-9a-f]{32}", nonce):
        raise ValueError("Missing disposable compiler nonce")
    scripts = read_archive(raw)
    main = next(row for row in scripts if row[1]==b"Main")
    src = zlib.decompress(main[2]).decode("utf-8")
    boundary = '      File.binwrite("Data/blue-mapid-setup-compiled.txt", "' + nonce + '," + counts.join(","))'
    require = [
        '      raise "wrong build context" unless ENV["BLUE_MAPID_SETUP_NONCE"] == "'+nonce+'"',
        '      raise "compiler has not consumed request" if File.exist?("Data/blue-compile-request.txt")',
        '      raise "invalid indexed maps" unless load_data("Data/MapInfos.rxdata").keys.sort == [',
        CALL, LEGACY, ELM, boundary,
    ]
    if not all(src.count(row)==1 for row in require) or \
       [src.index(row) for row in require] != sorted(src.index(row) for row in require) or \
       "BlueMapIDKalosR04Admission" in src:
        raise ValueError("R04 requires the unmodified and ordered 991-map native compile boundary")
    new = src.replace(boundary, POST+boundary)
    if new.replace(POST, "", 1)!=src:
        raise ValueError("R04 would rewrite preceding compiler logic")
    main[2]=RubyString(zlib.compress(new.encode("utf-8")))
    encoded=b"\x04\x08"+dump(scripts)
    if read_archive(encoded)!=scripts:
        raise ValueError("R04 compile archive did not round-trip")
    return encoded
