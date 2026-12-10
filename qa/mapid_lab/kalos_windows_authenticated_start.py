"""Detached Kalos start renderer for the isolated Windows QA branch only.

Selection names a region, not a starter and not a save. This prepares text only.
The actual release is untouched and a positive compiled-world seal does not exist yet.
"""
from hashlib import sha1
from scripts.mapid_windows.regional_title_adapter import render as stock_mapid_title, once

TITLE_GIT = "0be43fdf0b7ac26244bf0c9c2ffd963da7df4def"
RUNTIME_GIT = "4ad1af494b2a4e526237c76516fc7f7239995367"


def checked(raw, git):
    raw=raw.replace(b"\r\n", b"\n")
    if sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=git:
        raise ValueError("Unrecognized source of stock New Game")
    return raw.decode("utf-8-sig")


def render(title, runtime):
    title=stock_mapid_title(checked(title,TITLE_GIT))
    runtime=checked(runtime,RUNTIME_GIT)
    title=once(title, '["Kalos (indisponível)", :unavailable]', '["Kalos (indisponível)", :kalos]')
    token="[:johto, :hoenn, :sinnoh].include?(region)"
    if title.count(token)!=3:
        raise ValueError("Expected exactly three ordinary MapID launch controls")
    regions="[:johto, :hoenn, :sinnoh, :kalos].include?(region)"
    title=once(title,"return false unless mapid_lab_title? && "+token,"return false unless mapid_lab_title? && "+regions)
    if title.count("if mapid_lab_title? && "+token)!=2:
        raise ValueError("Unexpected label or choose handler")
    title=title.replace("if mapid_lab_title? && "+token,
                        "if (region == :kalos || mapid_lab_title?) && "+regions)
    title=once(title,'sinnoh: "Sinnoh"}.fetch(region)','sinnoh: "Sinnoh", kalos: "Kalos"}.fetch(region)')
    runtime=once(runtime,'"SINNOH" => (3000...4000)}',
                 '"SINNOH" => (3000...4000), "KALOS" => (5000...6000)}')
    runtime=once(runtime,'"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze}',
                 '"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze,\n'
                 '              "KALOS"=>[:CHESPIN,:FENNEKIN,:FROAKIE].freeze}')
    before="    raw = BlueMapIDRegionalPrologue.verified_spawn(region)"
    after='''    raw = if region == "KALOS"
            if defined?(BlueMapIDKalosStartSeal)
              BlueMapIDKalosStartSeal.verified_spawn
            end
          else
            BlueMapIDRegionalPrologue.verified_spawn(region)
          end'''
    runtime=once(runtime,before,after)
    return title,runtime
