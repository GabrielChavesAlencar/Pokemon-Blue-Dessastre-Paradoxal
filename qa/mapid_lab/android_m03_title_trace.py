"""Diagnostic milestones for one disposable Android title transition, never the source installer."""
from hashlib import sha256
import re
import zlib

from android_m03_inert_observer_assembly import compile_check, rows_
from android_m03_normal_boot_contract import PREFIX
from android_m03_ui_hook_draft import PINS
from windows_boot import RubyString, dump, need

INTRO = (747246, b"UI_SplashesAndTitleScreen")
INTRO_SHA = "18b07f58ab743f6db17e316b0d77a9d729b4ad3a823e3b7742b1c55f1f23fe0f"
STAGES = ("close_entered", "before_bgm_stop", "after_bgm_stop", "fade_returned",
          "load_scene_created", "load_panels_created", "menu_panels")
CRLF = b"\r\n"

HELPER = rb'''
module BlueM03QATitleTrace
  ROOT_NAME = "__NONCE__"
  TOKEN = "__TOKEN__"
  STAGES = %w(close_entered before_bgm_stop after_bgm_stop fade_returned load_scene_created load_panels_created menu_panels)
  def self.note(stage)
    return unless STAGES.include?(stage)
    BlueMapIDAndroidProfile.slot!
    root = BlueMapIDAndroidProfile::ROOT
    return unless File.basename(root) == ROOT_NAME
    path = File.join(root, "qa-m03-title-#{TOKEN}-#{stage}.txt")
    File.open(path, File::WRONLY | File::CREAT | File::EXCL, 0600) do |f|
      f.write("M03_QA_TITLE #{TOKEN} #{Process.pid} #{stage}\n")
    end
  rescue SystemCallError, ArgumentError
    # Probes never change the origin scene behavior or save contents.
    nil
  end
end

'''
START = b"  def close_title_screen(scene, *args)\r\n"
CLOSE = (START + b"    fade_out_title_screen(scene)\r\n"
         b"    sscene = PokemonLoad_Scene.new\r\n"
         b"    sscreen = PokemonLoadScreen.new(sscene)\r\n"
         b"    sscreen.pbStartLoadScreen\r\n  end\r\n")
STOP = (b"    @pic2.clearProcesses\r\n    @pic2.moveOpacity(0, FADE_TICKS, 0)\r\n"
        b"    pbBGMStop(1.0)\r\n    pictureWait\r\n    scene.dispose   # Close the scene\r\n  end\r\n")
SCENE = (b"    @scene.pbStartScene(commands, show_continue, @save_data[:player], @save_data[:stats], map_id)\r\n"
         b"    @scene.pbSetParty(@save_data[:player]) if show_continue\r\n"
         b"    @scene.pbStartScene2\r\n    loop do\r\n      command = @scene.pbChoose(commands)\r\n")
SEAM = CRLF.join((b'    @sprites["cmdwindow"].commands = commands',
                  b'    loop do', b'      Graphics.update', b'      Input.update', b'      pbUpdate', b''))
MENU = rb'''
      unless @blue_m03_title_traced
        qa_labels = [_INTL("MapID Lab (Preview)"), _INTL("New Game")]
        if @commands.equal?(commands) && qa_labels.uniq.length == 2 &&
           qa_labels.all? { |label| commands.count(label) == 1 }
          qa_visible = qa_labels.all? do |label|
            panel = @sprites["panel#{commands.index(label)}"]
            panel && panel.visible && panel.bitmap && !panel.bitmap.disposed? &&
              panel.x < Graphics.width && panel.y < Graphics.height &&
              panel.x + panel.bitmap.width > 0 && panel.y + panel.bitmap.height > 0
          end
          if qa_visible
            BlueM03QATitleTrace.note("menu_panels")
            @blue_m03_title_traced = true
          end
        end
      end
'''.lstrip(b"\n").replace(b"\n", CRLF)


def inject(code, source, old, new):
    need(source.count(old) == code.count(old) == 1 and new not in code, "diagnostic anchor differs")
    result = code.replace(old, new, 1)
    need(result.count(new) == 1 and result.replace(new, old, 1) == code,
         "nonreversible diagnostic edit")
    return result


def mark(stage):
    return b'    BlueM03QATitleTrace.note("' + stage + b'")\r\n'


def with_title_trace(candidate, nonce, token):
    need(re.fullmatch(r"[0-9a-f]{24}", nonce) and re.fullmatch(r"[0-9a-f]{32}", token),
         "unexpected diagnostic identity")
    rows = rows_(candidate)
    intro_idx, = [i for i, row in enumerate(rows) if tuple(row[:2]) == INTRO]
    load_idx, = [i for i, row in enumerate(rows) if row[:2] == [PINS["UI_Load"][0], b"UI_Load"]]
    intro = zlib.decompress(rows[intro_idx][2])
    load = zlib.decompress(rows[load_idx][2])
    need(sha256(intro).hexdigest() == INTRO_SHA and b'_INTL("MapID Lab (Preview)")' in load,
         "unexpected stock intro or preview title code")
    helper = HELPER.lstrip(b"\n").replace(b"__NONCE__", (PREFIX + nonce).encode("ascii")).replace(
        b"__TOKEN__", token.encode("ascii")).replace(b"\n", CRLF)
    close = CLOSE.replace(START, START + mark(b"close_entered"), 1)
    close = close.replace(b"    fade_out_title_screen(scene)\r\n",
                          b"    fade_out_title_screen(scene)\r\n" + mark(b"fade_returned"), 1)
    close = close.replace(b"    sscreen = PokemonLoadScreen.new(sscene)\r\n",
                          b"    sscreen = PokemonLoadScreen.new(sscene)\r\n" + mark(b"load_scene_created"), 1)
    stop = STOP.replace(b"    pbBGMStop(1.0)\r\n", mark(b"before_bgm_stop") + b"    pbBGMStop(1.0)\r\n" +
                        mark(b"after_bgm_stop"), 1)
    changed_intro = helper + inject(inject(intro, intro, CLOSE, close), intro, STOP, stop)
    changed_load = inject(load, load, SCENE, SCENE.replace(
        b"    @scene.pbStartScene2\r\n", mark(b"load_panels_created") + b"    @scene.pbStartScene2\r\n", 1))
    changed_load = inject(changed_load, load, SEAM, SEAM + MENU)
    for idx, text in ((intro_idx, changed_intro), (load_idx, changed_load)):
        compile_check(text)
        rows[idx][2] = RubyString(zlib.compress(text))
    result = b"\x04\x08" + dump(rows)
    original, revised = rows_(candidate), rows_(result)
    need(len(original) == len(revised) and
         {i for i, (a, b) in enumerate(zip(original, revised)) if a != b} == {intro_idx, load_idx},
         "changed a non-title section")
    return result
