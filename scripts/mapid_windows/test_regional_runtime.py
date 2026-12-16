"""Run the Ruby rules on a staged game, extracting sources from that game only."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

from server.ruby_marshal import loads


def run(runtime, command):
    rows = loads((runtime / "Data/Scripts.rxdata").read_bytes())
    scripts = {}
    for _, key, payload in rows:
        if key in (b"Main", b"PokemonBag"):
            if key in scripts:
                raise ValueError("Ambiguous script name")
            scripts[key] = zlib.decompress(payload)
    flash, = re.findall(rb'\["([0-9a-f]+)"\]\.pack\("H\*"\), "BluePocoKantoFlashPort\.rb"', scripts[b"Main"])
    plugins = loads((runtime / "Data/PluginScripts.rxdata").read_bytes())
    story, = [row for row in plugins if row[0] == b"Blue Battle Presentation and Story"]
    economy, = [zlib.decompress(p[-1]) for p in story[2] if p[0] == b"Economy.rb"]
    disk = runtime / "Plugins/ZZZZ Blue Story and Presentation/Economy.rb"
    if (economy != disk.read_bytes() or economy.count(b"Data/Map9079.rxdata") != 1 or
            b"Data/Map079.rxdata" in economy):
        raise ValueError("Unmigrated Decades merchant in Economy.rb")
    source, = [zlib.decompress(p[-1]).decode("utf-8-sig") for p in story[2] if p[0] == b"RegionStart.rb"]
    embedded, = re.findall(rb'\["([0-9a-f]+)"\]\.pack\("H\*"\)\.force_encoding\(Encoding::UTF_8\), "PreviewLateInit\.rb"', scripts[b"Main"])
    preview = bytes.fromhex(embedded.decode()).decode("utf8")
    # Retain the actual ID checks, including Paldea terrain and spawn constraints.
    base = source[source.index("module BlueMapIDRegionalPrologue\n"):]
    base = base[:base.index("\n  end", base.index("def self.exact_world?"))]
    paldea = source[source.index("module BlueWindowsPaldeaPrologue\n"):]
    paldea = paldea[:paldea.index("\n  def verified_spawn")]
    kanto = source[source.index("module BlueWindowsPocoKanto\n"):]
    kanto = kanto[:kanto.index("\n  def self.install!")]
    mount = preview[preview.index("  module Mount\n"):preview.index("  module Title\n")]
    labels = preview[preview.index("  NAMES = "):preview.index("  SPECS = ")]
    guard = (base + "\n  end\nend\n" + paldea + "\nend\n" + kanto + "\nend\n" +
             "module BlueWindowsPocoPreview\n" + labels +
             "  def self.admitted?(index); NAMES.all? { |id,name| index[id]&.name == name }; end\n" +
             mount + "\nend\nBlueMapIDRegionalPrologue.singleton_class.tap do |sc|\n" +
             "  sc.prepend(BlueWindowsPaldeaPrologue)\n  sc.prepend(BlueWindowsPocoKanto::PreservePrologues)\n" +
             "  sc.prepend(BlueWindowsPocoPreview::Mount)\nend\n")
    suite = Path(__file__).with_name("test_mapid_regional.rb").resolve()
    with tempfile.TemporaryDirectory(prefix="mapid-rules-") as tmp:
        (Path(tmp) / "PokemonBag.rb").write_bytes(scripts[b"PokemonBag"])
        (Path(tmp) / "BluePocoKantoFlashPort.rb").write_bytes(bytes.fromhex(flash.decode()))
        (Path(tmp) / "WorldGuard.rb").write_bytes(guard.encode("utf8"))
        for fixture in ("dlc_continuation_test.rb","artazon_test.rb"):
            (Path(tmp)/fixture).write_bytes(suite.with_name(fixture).read_bytes())
        subprocess.run([*command, str(suite)], check=True, cwd=runtime,
                       env=dict(os.environ, MAPID_TEST_SOURCES=tmp))


if __name__ == "__main__":
    import sys
    run(Path(sys.argv[1]).resolve(), sys.argv[2:] or ["ruby"])
