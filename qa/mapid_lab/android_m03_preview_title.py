"""Add a preview-only lab entry without changing the ordinary Decades start."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from android_m03_fixture_spawn_draft import START
from android_m03_inert_observer_assembly import compile_check, rows_
from android_m03_normal_boot_contract import LABEL, PREFIX, build, guard
from android_m03_ui_hook_draft import PINS, section_
from windows_boot import RubyString, SCRIPT_SHA, dump, need

LABEL_MENU = b"MapID Lab (Preview)"
NL = b"\r\n"
INSERT = b'    commands[cmd_mapid_preview = commands.length] = _INTL("MapID Lab (Preview)") unless show_continue' + NL
INIT = b"    cmd_mapid_preview = -2" + NL
# Stock Game.start_new refreshes opacity but does not bind a walking sprite
# until movement. The Lab fixture has no autorun starter event. Give only
# this preview the stock waiting-character bitmap before Scene_Map draws.
CASE = NL.join((b"      when cmd_mapid_preview", b"        return if show_continue",
                b"        @scene.pbEndScene", b"        " + START,
                b"        Game.start_new", b"        $game_player.refresh_charset", b"        return", b""))
PLAYER = (142151, b"Game_Player")
PLAYER_SHA256 = "e2eb5cb6cd2665d2bf0339439122bbae7d5b7a5fca287257616b83378e6e57de"

def patch(stock, image, *, host_ruby=True):
    need(hashlib.sha256(stock).hexdigest() == SCRIPT_SHA, "wrong preview base")
    original = rows_(stock)
    player, = [row for row in original if tuple(row[:2]) == PLAYER]
    player_code = zlib.decompress(player[2])
    need(hashlib.sha256(player_code).hexdigest() == PLAYER_SHA256 and
         len(re.findall(rb"(?m)^  def refresh_charset(?:\(\))?\r?$", player_code)) == 1,
         "unexpected stock player charset method")
    normal = rows_(image)
    need(len(normal) == 1+len(original) and normal[0][1] == LABEL and
         [r[:2] for r in normal[1:]] == [r[:2] for r in original], "wrong preview archive framing")
    idx, = [i for i, row in enumerate(normal) if row[:2] == [PINS["UI_Load"][0], b"UI_Load"]]
    ui = section_(original, "UI_Load")
    need(ui == zlib.decompress(normal[idx][2]), "normal title section changed")
    pairs = (
        (b"    cmd_new_game     = -1" + NL, INIT),
        (b'    commands[cmd_new_game = commands.length]  = _INTL("New Game")' + NL, INSERT),
        (b"        Game.start_new" + NL + b"        return" + NL, CASE),
    )
    updated = ui
    for anchor, block in pairs:
        need(updated.count(anchor) == 1 and block not in updated, "ambiguous preview title insertion")
        updated = updated.replace(anchor, anchor+block, 1)
    restored = updated
    for _, block in pairs:
        need(restored.count(block) == 1, "ambiguous reverse preview edit")
        restored = restored.replace(block, b"", 1)
    need(restored == ui and updated.count(START) == 1, "existing title behavior must remain unchanged")
    if host_ruby:
        compile_check(updated)
    normal[idx][2] = RubyString(zlib.compress(updated))
    result = b"\x04\x08" + dump(normal)
    need([i for i,(a,b) in enumerate(zip(rows_(image), rows_(result))) if a != b] == [idx],
         "preview modified another section")
    return result, updated

RUBY = rb'''
require "ostruct"
module Settings
  LANGUAGES = [:one]
end
module Game
  def self.start_new
    puts "new:#{$data_system.start_map_id}:#{$data_system.start_x}:#{$data_system.start_y}"
    $game_player = Object.new
    def $game_player.refresh_charset
      puts "preview_charset:refreshed"
    end
  end
  def self.load(data)
    puts "continue:#{data[:map_factory].map.map_id}"
  end
end
def _INTL(s); s; end
def pbPlayDecisionSE; end
class Scene
  def pbStartScene(commands, *)
    raise "wrong visibility" unless commands.include?("MapID Lab (Preview)") == (ENV["M03_SAVED"] == "0")
  end
  def pbStartScene2; end
  def pbEndScene; end
  def pbSetParty(*); end
  def pbChoose(commands); commands.index(ENV.fetch("M03_MENU")) || raise("missing title command"); end
end
class PokemonLoadScreen
  def run_test
    @scene = Scene.new
    @save_data = ENV["M03_SAVED"] == "1" ? {
      player: OpenStruct.new(mystery_gift_unlocked: false),
      map_factory: OpenStruct.new(map: OpenStruct.new(map_id: 10000))
    } : {}
    $data_system = OpenStruct.new(start_map_id: 35, start_x: 4, start_y: 11)
    pbStartLoadScreen
  end
end
PokemonLoadScreen.allocate.run_test
'''

def proof(stock):
    nonce = "67"*12
    with TemporaryDirectory(prefix="m03-preview-title-") as tmp:
        root = (Path(tmp) / (PREFIX + nonce)).as_posix()
        normal = build(stock, guard(root, nonce))
        image, ui = patch(stock, normal)
        portable_base = build(stock, guard(root, nonce), host_ruby=False)
        need(patch(stock, portable_base, host_ruby=False) == (image, ui),
             "Termux-only title archive differs from host-Ruby-verified bytes")
        need(image != normal, "preview lacks title route")
        start = ui.index(b"  def pbStartLoadScreen" + NL)
        stop = ui.rfind(b"end" + NL)
        check = b"class PokemonLoadScreen\n" + ui[start:stop] + b"end\n" + RUBY
        for option, saved, expected in (
            ("New Game", "0", b"new:35:4:11\n"),
            ("MapID Lab (Preview)", "0", b"new:999:10:6\npreview_charset:refreshed\n"),
            ("Continue", "1", b"continue:10000\n"),
        ):
            result = subprocess.run(["ruby"], input=check, capture_output=True, timeout=10,
                                    env={"M03_MENU":option, "M03_SAVED":saved})
            need(result.returncode == 0 and result.stdout == expected and not result.stderr,
                 result.stderr.decode(errors="replace"))
        try:
            patch(stock, image)
        except ValueError:
            pass
        else:
            raise AssertionError("repatch unexpectedly accepted")
    print("M03_PREVIEW_TITLE_OK default_decades=unchanged clean_lab=999,10,6 preview_charset=once continue=unchanged slot_guard=ok native=false portable_bytes_match=true")

if __name__ == "__main__":
    proof(Path(sys.argv[1]).read_bytes())
