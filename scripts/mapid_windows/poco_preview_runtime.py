"""Render scoped title/runtime source for the existing five preview maps."""
import hashlib
import json
from pathlib import Path
from .poco_decades_graphics import digest, require

ROOT=Path(__file__).parent
TITLE_CHECK="[:johto, :hoenn, :sinnoh, :paldea].include?(region)"
OLD_LABEL='paldea: "Paldea"'
WINDOWS_API_ZIP="f3f933f3dd827f698f83016fdf5bb30f21ff5529266d256572771efb5df6597e"


def exact_title(raw):
    text=raw.decode("utf8")
    for name,code in (("Alola","alola"),("Galar","galar")):
        previous=f'["{name} (indisponível)", :unavailable]'
        require(text.count(previous)==1,f"{name} title ownership unclear")
        text=text.replace(previous,f'["{name} (prévia sem save)", :{code}]')
    require(text.count(TITLE_CHECK)==3 and text.count(OLD_LABEL)==1,"incompatible title routing")
    text=text.replace(TITLE_CHECK,"[:johto, :hoenn, :sinnoh, :paldea, :alola, :galar].include?(region)")
    return text.replace(OLD_LABEL,OLD_LABEL+', alola: "Alola (prévia sem save)", galar: "Galar (prévia sem save)"').encode("utf8")


def callback(pin):
    return (ROOT/"PocoWindowsPreviewRuntime.rb").read_bytes()+(
        f'\nraise "A prévia de Alola/Galar não passou sua verificação de arquivos" unless '
        f'BlueWindowsPocoPreview.bind!("{pin}")\n').encode("utf8")

def adapt_encounters(raw):
    """Keep the audited POCO encounter logic; replace only platform adapters."""
    text=raw.decode("utf8")
    pairs = {
        'BlueKalosAndroidBoot.owned? && BlueGalarAndroidPreview.bound?': 'BlueWindowsPocoPreview.available?("ALOLA") && BlueWindowsPocoPreview.available?("GALAR")',
        '    BlueAlolaSharedAndroid.singleton_class.prepend(AlolaUseOverlay)\n': '',
        'BlueAlolaSharedAndroid.visiting?': 'BlueWindowsPocoPreview.visiting?("ALOLA")',
        'BlueAlolaSharedAndroid.new_game?': 'BlueWindowsPocoPreview.new_game?("ALOLA")',
        'BlueGalarAndroidVisit.active?': 'BlueWindowsPocoPreview.visiting?("GALAR")',
        'BlueGalarAndroidPreview.initialized?': 'BlueWindowsPocoPreview.new_game?("GALAR")',
    }
    for before, after in pairs.items():
        require(before in text,f"mobile encounter scope anchor missing: {before}")
        text=text.replace(before,after)
    start=text.index("  # New Game must not prepend")
    end=text.index("  def self.installed?",start)
    require("module AlolaUseOverlay" in text[start:end],"unexpected mobile fallback shim")
    text=text[:start]+text[end:]
    text=text.replace("    crypto = BlueMapIDKalosStartSeal.crypto\n    return false unless crypto && File.file?(ALOLA_CSV) && !File.symlink?(ALOLA_CSV) &&\n      crypto.sha256(File.binread(ALOLA_CSV)) == ALOLA_SHA\n",
                      "    return false unless File.file?(ALOLA_CSV) && !File.symlink?(ALOLA_CSV) &&\n      BlueSinnohQA.sha256_file(ALOLA_CSV) == ALOLA_SHA\n")
    require(not any(key in text for key in ("BlueGalarAndroid","BlueKalosAndroid","BlueAlolaSharedAndroid",
                                            "BlueMapIDKalosStartSeal")),"unexpected inherited mobile loader")
    return text.replace("BluePocoPreviewWild","BlueWindowsPocoPreviewWild").encode("utf8")


def runtime_sources(stage, windows, title):
    """Return an inert pending installer bundle, never modify the QA/runtime input."""
    from .poco_decades_graphics import read
    from .poco_previews import ALOLA_GRAPHICS, ALOLA_SUPPORT, GALAR_GRAPHICS, MAPS
    stage,windows=Path(stage),Path(windows)
    staged=json.loads(read(stage,"manifest.json"))
    require(staged["title_npc_not_wired"] and not staged["activation"] and
            {int(i) for i in staged["maps"]}==set(MAPS),"wrong base preview delta")
    roles={
        "FRLG_Preview_Outside":["FRLG_Preview_Sea","FRLG_Preview_Sea without shore",
            "FRLG_Preview_Sea deep","FRLG_Preview_Sand shore","FRLG_Preview_Flowers1",
            "FRLG_Preview_Water rock","FRLG_Preview_Fountain1"],
        "FRLG_Preview_Interior general":["FRLG_Preview_Fountain2"],
    }
    files={}
    pins={}
    for path in (*MAPS.values(),*GALAR_GRAPHICS,*ALOLA_GRAPHICS):
        fallback=not path in staged["files"]
        raw=read(windows,path) if fallback else read(stage,"overlay/"+path)
        require(not fallback or path in ALOLA_GRAPHICS,"preview maps/banks must be staged")
        require(fallback or digest(raw)==staged["files"][path]["after_sha256"],f"staged data changed: {path}")
        pins[path]=digest(raw)
    for key, names in roles.items():
        path=f"Graphics/Tilesets/{key}.png"
        pins[path]=digest(read(windows,path))
        for name in names:
            path=f"Graphics/Autotiles/{name}.png"
            pins[path]=digest(read(windows,path))
    for path in ALOLA_SUPPORT:
        source=read(stage,"reference/"+path)
        files[path]=source
        pins[path]=digest(source)
    path="Data/PocoWindowsPreviewEncounters.rb"
    files[path]=adapt_encounters(read(stage,"reference/Data/blue-mapid-poco-av/Encounters.rb"))
    pins[path]=digest(files[path])
    receipt=(json.dumps(pins,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii")
    files["Data/blue-windows-poco-preview-receipt.json"]=receipt
    render=callback(digest(receipt))
    render=(b'load "Data/alola_starter_event.rb"\nload "Data/alola_primary_v01_native_zones.rb"\n'+render+
            b'\nload "Data/PocoWindowsPreviewEncounters.rb"\n'
            b'raise "O motor da grama das pr\xc3\xa9vias n\xc3\xa3o est\xc3\xa1 pronto" unless BlueWindowsPocoPreviewWild.install!\n')
    return {"title_source":exact_title(title),"late_initializer":render,"files":files,"receipt_sha":digest(receipt)}


def main():
    from argparse import ArgumentParser
    from tempfile import TemporaryDirectory
    p=ArgumentParser(description=__doc__)
    for field in ("stage","windows","title","output"):
        p.add_argument("--"+field,type=Path,required=True)
    a=p.parse_args()
    stage,windows,out=(k.resolve() for k in (a.stage,a.windows,a.output))
    require(not out.exists() and out.parent.is_dir() and not out.is_relative_to(windows),
            "output must be new and outside the Windows runtime")
    bundle=runtime_sources(stage,windows,a.title.read_bytes())
    with TemporaryDirectory(prefix=".preview-runtime-",dir=out.parent) as tmp:
        current=Path(tmp)/"verified"
        files=bundle["files"]
        files["CompiledSource/TitleKanto.rb"]=bundle["title_source"]
        files["CompiledSource/PreviewLateInit.rb"]=bundle["late_initializer"]
        for path,blob in files.items():
            target=current/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(blob)
        require(not out.exists(),"preview runtime output became occupied")
        current.rename(out)
    print("PREVIEW_RUNTIME_SOURCE_ONLY",bundle["receipt_sha"],len(files))


if __name__=="__main__":
    main()
