"""Detached checks: synthetic game records; never load a personal save."""
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_d99_flash as flash
from server.ruby_marshal import RubyObject

ROOT = Path(__file__).resolve().parents[2]
BASE = b"""[HM05]
Pocket = 9
FieldUse = HM
Move = WATERFALL
[TM70]
Pocket = 9
FieldUse = TR
Move = FLASH
"""


def sources():
    policy = (ROOT / "scripts/battle_polish/RegionalPolicy.rb").read_bytes()
    pilot = (ROOT / "scripts/regions/KantoPilot.rb").read_bytes()
    aide = (ROOT / "scripts/regions/KantoK04Field.rb").read_bytes()
    return policy, pilot + b"\n" + aide.strip() + b"\n"


def item(id, move, kind, reusable=False):
    return RubyObject("GameData::Item", {"@id": id, "@pocket": 9, "@move": move,
                                        "@field_use": kind, "@consumable": not reusable})


class AndroidFlashTest(unittest.TestCase):
    def test_prior_android_item_returns_with_exact_machine_metadata(self):
        plan = flash.plan({"items.txt": BASE}, *sources())
        self.assertEqual(flash.item_fields({flash.PBS: plan[flash.PBS]})[flash.ITEM],
                         flash.machine(9, b"HM", b"FLASH", True))
        self.assertIn(b"return :pokemon unless selected", plan[flash.POLICY])
        self.assertIn(b"$bag.has?(ids.first)", plan[flash.PILOT])

    def test_unowned_edit_is_rejected_before_any_write(self):
        for tables, policy, pilot in (
            ({"items.txt": BASE, "items_collision.txt": flash.ITEM_SOURCE}, *sources()),
            ({"items.txt": BASE.replace(b"WATERFALL", b"FLASH")}, *sources()),
            ({"items.txt": BASE.replace(b"FieldUse = TR", b"FieldUse = HM")}, *sources()),
            ({"items.txt": BASE}, sources()[0].replace(b"def self.state", b"def self.bad_state"), sources()[1]),
            ({"items.txt": BASE}, sources()[0], sources()[1].replace(flash.AIDE_GRANT.encode(), b"")),
        ):
            with self.subTest(tables=tables), self.assertRaises(ValueError):
                flash.plan(tables, policy, pilot)

    def test_real_compiler_semantics_checked_before_accepting(self):
        stock = {"HM05": item("HM05", "WATERFALL", 4, True), "TM70": item("TM70", "FLASH", 5)}
        alias = item(flash.ITEM, "FLASH", 4, True)
        good = {**stock, flash.ITEM: alias}
        for table, error in ((good, None), (stock, flash.ITEM),
                             ({**good, flash.ITEM: item(flash.ITEM, "FLASH", 5)}, flash.ITEM),
                             ({**good, "HM05": item("HM05", "FLASH", 4, True)}, "HM05")):
            with patch.object(flash, "loads", return_value=table):
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        flash.verify_catalogue(b"synthetic")
                else:
                    flash.verify_catalogue(b"synthetic")

    @unittest.skipUnless(shutil.which("ruby"), "Ruby not available")
    def test_menu_item_lookup_and_real_policy_with_disposable_in_memory_bag(self):
        plan = flash.plan({"items.txt": BASE}, *sources())
        fixture = r"""
module GameData
  class Item
    DATA = {}
    def self.try_get(id); DATA[id]; end
    def self.get(id); DATA.fetch(id) { raise "Unknown ID #{id}." }; end
    def self.exists?(id); DATA.key?(id); end
    def self.each(&handler); DATA.each_value(&handler); end
  end
end
ItemRow = Struct.new(:id, :move, :kind) do
  def is_HM?; kind == :HM; end
end
def check(actual, expected)
  raise "expected #{expected.inspect}, received #{actual.inspect}" unless actual == expected
end
legacy = :BLUE_KANTO_HM_FLASH
items = GameData::Item
items::DATA[:HM05] = ItemRow.new(:HM05, :WATERFALL, :HM)
items::DATA[:TM70] = ItemRow.new(:TM70, :FLASH, :TR)
def visible_machine_move(entry)
  GameData::Item.get(entry[0]).move
end
bag_entries = [[legacy, 3]]
begin
  visible_machine_move(bag_entries.first)
  raise "original lookup unexpectedly succeeded"
rescue RuntimeError => e
  raise unless e.message == "Unknown ID #{legacy}."
end
items::DATA[legacy] = ItemRow.new(legacy, :FLASH, :HM)
check(visible_machine_move(bag_entries.first), :FLASH)
check(items.get(:HM05).move, :WATERFALL)
check(items.get(:TM70).is_HM?, false)

module BlueRegions
  def self.field_access(state, region, action, ready)
    raise unless region == "KANTO" && action == "FLASH" && ready == false
    $has_badge ? :tool : :badge
  end
end
PartyMon = Struct.new(:moves, :compatible) do
  def egg?; false; end
  def fainted?; false; end
  def compatible_with_move?(move); compatible && move == :FLASH; end
end
class FixtureBag
  def initialize(entries); @entries = entries; end
  def has?(id)
    GameData::Item.get(id)
    @entries.any? { |entry| entry[0] == id && entry[1] > 0 }
  end
end
def BlueRegionalPolicy.state; {"current"=>"KANTO"}; end
mon = PartyMon.new([], true)
$player = Struct.new(:party).new([mon])
$bag = FixtureBag.new(bag_entries)
$has_badge = false
check(BlueRegionalPolicy.field_result(:FLASH), :badge)
$has_badge = true
check(BlueRegionalPolicy.field_result(:FLASH), :allowed)
check(mon.moves, [])
check(bag_entries, [[legacy, 3]])
mon.compatible = false
check(BlueRegionalPolicy.field_result(:FLASH), :pokemon)
mon.compatible = true
bag_entries.replace([[:HM05, 2], [:TM70, 1]])
check(BlueRegionalPolicy.field_result(:FLASH), :hm)
items::DATA.delete(legacy)
check(BlueRegionalPolicy.field_result(:FLASH), :hm)
puts "MAPID_ANDROID_FLASH_FIXTURE_OK"
"""
        result = subprocess.run(["ruby", "-"], input=plan[flash.POLICY] + fixture.encode(),
                                capture_output=True, check=True, timeout=15)
        self.assertIn(b"MAPID_ANDROID_FLASH_FIXTURE_OK", result.stdout)
