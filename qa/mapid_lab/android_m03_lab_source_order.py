"""Source witness for the label attached to the second title row in the clean Lab preview."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from android_m03_normal_boot_contract import build, guard
from android_m03_preview_title import INSERT, NL, RUBY, patch
from windows_boot import SCRIPT_SHA

BASE = "m03-lab-input-assets"
REL = "Scripts.stock.rxdata"


def expected_archive(root, nonce, *, check_order=False):
    if (not re.fullmatch(r"[0-9a-f]{24}", nonce) or
            root != "/storage/emulated/0/Download/BlueMapID-Android-Preview-" + nonce):
        raise ValueError("preview root and nonce differ")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    path = runner / BASE / REL
    if path.resolve(strict=True) != path or path.is_symlink() or not path.is_file() or not 1 <= path.stat().st_size <= 6_000_000:
        raise ValueError("unsafe stock script reference")
    stock=path.read_bytes()
    if sha256(stock).hexdigest()!= SCRIPT_SHA:
        raise ValueError("wrong official stock scripts")
    normal=build(stock,guard(root,nonce),host_ruby=False)
    archive,ui=patch(stock,normal,host_ruby=False)
    order=b'    commands[cmd_new_game = commands.length]  = _INTL("New Game")' + NL + INSERT
    if ui.count(order)!=1:
        raise ValueError("installed label and command arrangement differ")
    if check_order:
        anchor=b'    raise "wrong visibility" unless commands.include?("MapID Lab (Preview)") == (ENV["M03_SAVED"] == "0")'
        verified=b'    raise "wrong order" unless commands.first(2) == ["New Game", "MapID Lab (Preview)"]'
        if RUBY.count(anchor)!=1:
            raise ValueError("pinned synthetic menu harness missing")
        start=ui.index(b"  def pbStartLoadScreen" + NL)
        last=ui.rfind(b"end" + NL)
        program=b"class PokemonLoadScreen\n"+ui[start:last]+b"end\n"+RUBY.replace(anchor,verified,1)
        result=subprocess.run(["ruby"],input=program,capture_output=True,timeout=10,
                              env={"M03_MENU":"MapID Lab (Preview)","M03_SAVED":"0"})
        if result.returncode or result.stdout!=b"new:999:10:6\npreview_charset:refreshed\n" or result.stderr:
            raise ValueError("pinned clean menu order/dispatch proof refused")
        print("M03_LAB_SOURCE_ORDER_OK new_game_row=1 mapped_lab_row=2 preview_spawn=999,10,6 native=false")
    return sha256(archive).hexdigest()


if __name__=="__main__":
    tag="46"*12
    expected_archive("/storage/emulated/0/Download/BlueMapID-Android-Preview-"+tag,tag,check_order=True)
