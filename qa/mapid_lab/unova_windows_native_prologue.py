"""Mount the Nuvema gift only in the existing authorized hosted QA copy."""
import hashlib

from scripts.mapid_windows.deployment import need,plain
from scripts.mapid_windows.regional_start_stage import PLUGIN
from scripts.mapid_windows import runtime_prepare as native


def replace(data,old,new,count=1):
    need(data.count(old)==count,"native gift source seam differs")
    return data.replace(old,new)


def stage(game,start_source,gift_map):
    need(game==native.ROOT/".blue-work/kanto-mapid-reindexed-182" and
         hashlib.sha256(gift_map).hexdigest()=="a82be4ca90d051d9b3e905f0239ff1c0e4b8b9e16feb38bb470cfe35f465c9d4",
         "gift map not independently audited or worktree is not disposable")
    start=plain(game/PLUGIN/"RegionStart.rb")
    title=plain(game/PLUGIN/"TitleKanto.rb")
    maps=plain(game/"Data/Map4000.rxdata")
    r=start_source.decode("utf-8")
    q=title.read_text(encoding="utf-8-sig")
    r=replace(r,'"SINNOH" => (3000...4000)}.freeze',
                '"SINNOH" => (3000...4000), "UNOVA" => (4000...5000)}.freeze')
    r=replace(r,'"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze}.freeze',
                '"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze, "UNOVA"=>[:SNIVY,:TEPIG,:OSHAWOTT].freeze}.freeze')
    first=r.index("  SPAWNS = ")
    end=r.index("\n",first)
    row=r[first:end]
    need(row.endswith("}.freeze") and "UNOVA" not in row,"unverified prologue spawn table")
    r=r[:first]+row[:-len("}.freeze")]+',"UNOVA"=>[4000,8,6,2].freeze}.freeze'+r[end:]
    r=replace(r,'    SPAWNS[region]',"""    if region == "UNOVA"
      map=load_data("Data/Map4000.rxdata")
      gift=map.events[2]
      return nil unless defined?(BlueUnovaMapIDPhysicalGift) && gift && [gift.x,gift.y]==[8,5] &&
        gift.pages.any? { |page| page.trigger==0 && page.list.any? { |cmd|
          cmd.code==355 && cmd.parameters==["BlueUnovaMapIDPhysicalGift.play"]
        } }
    end
    SPAWNS[region]""")
    q=replace(q,'["Unova (indisponível)", :unavailable]','["Unova", :unova]')
    q=replace(q,'[:johto, :hoenn, :sinnoh].include?(region)','[:johto, :hoenn, :sinnoh, :unova].include?(region)',3)
    q=replace(q,'sinnoh: "Sinnoh"}.fetch(region)','sinnoh: "Sinnoh", unova: "Unova"}.fetch(region)')
    handler=(native.ROOT/"qa/mapid_lab/unova_windows_physical_gift.rb").read_bytes()
    need(handler.count(b"module BlueUnovaMapIDPhysicalGift")==1,"missing detached gift event behavior")
    # Patch only the already validated disposable runtime.
    start.write_bytes(r.encode("utf-8"))
    title.write_bytes(q.encode("utf-8"))
    maps.write_bytes(gift_map)
    gift=plain(game/PLUGIN/"UnovaPhysicalGift.rb")
    with gift.open("xb") as out:
        out.write(handler)
