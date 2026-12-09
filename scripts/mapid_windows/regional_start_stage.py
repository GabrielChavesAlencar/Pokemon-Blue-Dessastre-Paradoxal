"""Stage the opt-in five-region New Game adapter in the owned Windows runtime."""
from pathlib import Path

from scripts.mapid_windows.deployment import all_parents
from scripts.mapid_windows.regional_title_adapter import render

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = Path("Plugins/ZZZZ Blue Story and Presentation")
SIGNATURE = "BlueMapIDLabRegionalStart.enable!"
MARKER = "MAPID_SETUP_FIVE_STARTS_ADAPTER_STAGED"


def combined_sources(stock_title, rendered_region, adapter, *, android_single_new_game=False):
    if (rendered_region.count("module BlueRegionStart") != 1 or
            "BlueMapIDLabWindows-v1" not in rendered_region or
            "BlueMapIDLabRegionalStart" in rendered_region or SIGNATURE in adapter):
        raise ValueError("unexpected source or backup/new start adapter already staged")
    if not all(x in adapter for x in ("module BlueMapIDLabRegionalStart", "def self.enable!",
                                     "def self.available?", "def self.request_initial")):
        raise ValueError("missing explicit regional-start runtime interface")
    if not rendered_region.endswith("\n"):
        rendered_region += "\n"
    return (render(stock_title, android_single_new_game=android_single_new_game),
            rendered_region + "\n" + adapter.rstrip() + "\n" + SIGNATURE + "\n")


def prepare(game, *, android_single_new_game=False):
    game = all_parents(Path(game)).resolve(strict=True)
    if game != ROOT / ".blue-work/kanto-mapid-reindexed-182":
        raise ValueError("new-game overlay must not modify an installed or shared game")
    title = all_parents(game / PLUGIN / "TitleKanto.rb")
    start = all_parents(game / PLUGIN / "RegionStart.rb")
    reference = (ROOT / "scripts/battle_polish/TitleKanto.rb").read_text(encoding="utf-8-sig")
    if title.read_text(encoding="utf-8-sig") != reference:
        raise ValueError("stock TitleKanto differs before New Game staging")
    src = ROOT / "scripts/mapid_windows"
    runtime = (src / "RegionalStartRuntime.rb").read_text(encoding="utf-8-sig")
    title_text, start_text = combined_sources(reference, start.read_text(encoding="utf-8-sig"),
                                               runtime, android_single_new_game=android_single_new_game)
    title.write_bytes(title_text.encode("utf-8"))
    start.write_bytes(start_text.encode("utf-8"))
    print(MARKER, "johto=1002 hoenn=2000 sinnoh=3002 qa_hooks=0", flush=True)
