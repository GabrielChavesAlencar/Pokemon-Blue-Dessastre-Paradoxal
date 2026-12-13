"""Hosted real Route 2 Hop fight, one Endorsement, Star, and Band exchange.

Scratch-only composition of the accepted early story and native catalogs.
No trainer battles are activated elsewhere; no trainer data or save ships.
"""
from pathlib import Path
import inspect
import json
import os
import sys

import galar_g02_native_story_prefix as early
import galar_g02_native_route02_catalog as cat

ROOT=early.R
z=early.z
REPO=ROOT/"approved_galar_r02_catalog"
FILES=ROOT/"qa/mapid_lab"
MARKER="MAPID_GALAR_G02_NATIVE_R02_HOP_ENDORSEMENT_STAR_BAND_OK"
OLD_ASSEMBLE=early.assemble
OLD_OVERLAY=early.overlay

def guard_raw(raw):
    old='  PINS={}.freeze'
    new=('  PINS=(ENV["BLUE_GALAR_G02_STORY_REVISION"] ? '
         '{ENV.fetch("BLUE_GALAR_G02_STORY_REVISION")=>true} : {}).freeze')
    return z.once(raw,old,new)

def assemble(path):
    raw=OLD_ASSEMBLE(path).decode("utf8")
    raw=z.once(raw,"      Compiler.compile_trainer_types(*ty)\n      Compiler.compile_trainers(*teams)",
               "      BlueGalarG02NativeCatalog.compile!")
    raw=z.once(raw,"    c,dex=BlueGalarG02NativeSonia.setup(@profile)",
               "    need(BlueGalarG02NativeCatalog.verify_live!, \"native Route 2 compiler data missing\")\n    c,dex=BlueGalarG02NativeSonia.setup(@profile)")
    raw=z.once(raw,"    BlueGalarG02NativeStory.open(c,@profile)",
               "    BlueGalarG02NativeContinuation.install\n    BlueGalarG02NativeStory.open(c,@profile)")
    raw=z.once(raw,"  LIVE=[:leon_tutorial,:magnolia_chat].freeze","  LIVE=IDS.keys.freeze")
    raw=z.once(raw,"      read_hop:proc{|*|nil},read_award:method(:response).to_proc)",
              "      read_hop:BlueGalarG02NativeContinuation.method(:hop).to_proc,read_award:method(:response).to_proc)")
    raw=z.once(raw,"    return nil unless key==:magnolia_chat",
               "    return BlueGalarRoute2AfterBattle.active.receive(key,owner,interpreter) unless key==:magnolia_chat")
    raw=z.once(raw,'    g02_native_action(7254,[7025,11,16],2,[7012,42,12])\n    g02_walk(8,40)',
               '    g02_native_action(7254,[7025,11,16],2,[7012,42,12])\n    g02_story_hop_and_band\n    g02_native_action(7254,[7025,11,16],2,[7012,42,12])\n    g02_walk(8,40)')
    raw=z.once(raw,"    stop=System.uptime+17","    stop=System.uptime+(event_id==7292 ? 175 : 17)")
    raw=z.once(raw,'\\\"story_prefix_native\\\":#{@g02_story_prefix_native==true},',
               '\\\"story_prefix_native\\\":#{@g02_story_prefix_native==true},\\\"hop_band_native\\\":#{@g02_hop_band_native==true},')
    data=(FILES/"galar_g02_native_route02_catalog.rb").read_text(encoding="utf8")
    roles=(FILES/"galar_g02_native_hop_band_qa.rb").read_text(encoding="utf8")
    hop=guard_raw((ROOT/"scripts/regions/GalarRoute2HopCheckpoint.rb").read_text(encoding="utf8"))
    gifts=guard_raw((ROOT/"scripts/regions/GalarRoute2AfterBattle.rb").read_text(encoding="utf8"))
    return ("\n".join((raw,data,roles,hop,gifts))).encode()

def overlay(source):
    x=OLD_OVERLAY(source)
    # Stock Campaign remains unchanged in base, warm unrelated battles, and
    # all nonmatching native events, because the exemption checks live
    # trainer object identity, exact page and same owner, not class or name.
    scoped='''    campaign=plugin/"Campaign.rb"
    campaign_text=campaign.read_text(encoding="utf8")
    from galar_g01zc_windows_route01_wild_qa import once
    campaign_text=once(campaign_text,
      '      authored_galar_hop=defined?(BlueGalarFirstHopBattle) && BlueGalarFirstHopBattle.authored_opponents?(args[4])',
      '      authored_galar_hop=(defined?(BlueGalarFirstHopBattle) && BlueGalarFirstHopBattle.authored_opponents?(args[4])) || (defined?(BlueGalarRoute2HopCheckpoint) && BlueGalarRoute2HopCheckpoint.authored_opponents?(args[4]))')
    campaign_text=once(campaign_text,
      '      value=super\\n      return value unless BlueCampaign.active?',
      '      value=super\\n      return value if defined?(BlueGalarRoute2HopCheckpoint) && BlueGalarRoute2HopCheckpoint.authored_payout?(self)\\n      return value unless BlueCampaign.active?')
    campaign.write_bytes(campaign_text.encode("utf8"))
'''
    inputs="".join('        game/"PBS"/'+json.dumps(name)+':(ROOT/"approved_galar_r02_catalog/qa/mapid_lab/galar_route02_pbs"/'+json.dumps(name)+').read_bytes(),\n'
      for name in ("trainer_types_galar_route02.txt","trainers_galar_route02.txt","items_galar_route02.txt"))
    inputs+='        game/"Graphics/Trainers/BLUE_GALAR_R02_HOP.png":front,\n'
    x=z.once(x,"    additions={\n",scoped+"    additions={\n"+inputs)
    x=z.once(x,'proc.wait(timeout=425 if mode=="weald_continue"','proc.wait(timeout=550 if mode=="weald_continue"')
    return z.once(x,'"schema":"galar-g02-native-route02-leon-magnolia-prefix-v1"',
       '"schema":"galar-g02-native-route02-hop-band-v1","native_hop_battle_and_star_band_exchange":True')

def native_resume(game,profile,compile_pid,warm_pid,exe,staged):
    src=inspect.getsource(early.OLD_NATIVE_RESUME)
    src=z.once(src,'r["balls"]==proof["balls_before"]+5',
        'r.get("story_prefix_native") is True and r.get("hop_band_native") is True and r["balls"]==proof["balls_before"]+25')
    ns=dict(vars(z))
    exec(compile(src,"galar-native-route02-full-story-and-receipts","exec"),ns)
    return ns["y_resume"](game,profile,compile_pid,warm_pid,exe,staged)

def main(argv):
    early.base.checked_repo(REPO,"30198f18fc49129fd3b3fcf33c0832e648119150")
    source=Path(os.environ["RUNNER_TEMP"])
    proof=json.loads((source/"g02-route02-catalog/blue-galar-g02-route02-catalog-proof.json").read_bytes())
    early.check(proof.get("commit")=="2b3ea85bdbe34ba33f2fc0d74b8b36221cb31f80" and
          proof.get("native_trainer_rows")==6 and proof.get("native_item_rows")==5 and
          proof.get("base_restored") is True and proof.get("installer") is False,"wrong accepted compiler witness")
    prefix=json.loads((source/"g02-route02-story-prefix/blue-galar-g02-route02-story-prefix.json").read_bytes())
    early.check(prefix.get("commit")=="afc4b7dd93f23030899cb61d81fe586d62a2a772" and prefix.get("native_leon_20_once") is True and prefix.get("magnolia_native_heal") is True and
          prefix.get("base_restored") is True and prefix.get("installer") is False,"wrong accepted native Route 2 prefix")
    early.assemble,early.overlay,early.native_resume,early.MARKER=assemble,overlay,native_resume,MARKER
    early.main(argv)

if __name__=="__main__":main(sys.argv[1:])
