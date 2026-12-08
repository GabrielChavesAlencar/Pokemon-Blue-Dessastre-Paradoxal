# frozen_string_literal: true
require "digest"
require "zlib"
require_relative "paldea_a03u_guide_bag"

SCRIPTS = [1081746, "45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"].freeze
ITEMS = [284663, "9c5d51817432bbdeafc41736145750cbb7e976560e3b0d57a3a665609991a45f"].freeze
SECTIONS = {0 => "Settings", 6 => "Intl_Messages", 15 => "Validation", 100 => "GameData",
            127 => "Item", 270 => "PokemonBag"}.freeze

def need(ok, purpose)
  raise purpose unless ok
end

def exact_blob(path, receipt)
  size, digest = receipt
  data = File.binread(path, size + 1)
  need(data.bytesize == size && Digest::SHA256.hexdigest(data) == digest, "pinned input mismatch")
  data
end

def exercise(label)
  yield
  puts "PASS #{label}"
end

need(ARGV.length == 2, "expected exactly two stock byte streams")
stock = Marshal.load(exact_blob(ARGV[0], SCRIPTS))
need(stock.is_a?(Array) && stock.length > 270, "invalid pinned scripts table")
SECTIONS.each do |idx, name|
  row = stock.fetch(idx)
  need(row.is_a?(Array) && row.size == 3 && row[1] == name, "unexpected stock section")
  source = Zlib.inflate(row[2]).force_encoding(Encoding::UTF_8)
  need(source.valid_encoding?, "invalid script text encoding")
  Object.class_eval(source, "PinnedDecades/#{name}", 1)
end
catalog = Marshal.load(exact_blob(ARGV[1], ITEMS))
need(catalog.is_a?(Hash) && catalog.values.all? { |item| item.is_a?(GameData::Item) }, "invalid catalog")
GameData::Item::DATA.replace(catalog)
item = PaldeaA03uGuideBag::ITEM
guide = GameData::Item.get(item)
need(guide.id == item && guide.real_name == "Adventure Guide" && guide.pocket == 8 &&
     guide.is_key_item? && guide.field_use == 2 && !guide.consumed_after_use?, "Guide data changed")
need(PokemonBag.instance_method(:add_all).source_location.first == "PinnedDecades/PokemonBag" &&
     PokemonBag.instance_method(:add).source_location.first == "PinnedDecades/PokemonBag" &&
     ItemStorageHelper.method(:add).source_location.first == "PinnedDecades/PokemonBag", "not stock addition")
need(PokemonBag.pocket_count == 8 && Settings::BAG_MAX_POCKET_SIZE[7] == -1,
     "stock pocket eight is not unbounded")

other = catalog.values.find { |entry| entry.pocket == 8 && entry.id != item }&.id
outside = catalog.values.find { |entry| entry.pocket == 3 }&.id
need(other && outside, "no actual catalog fillers")
grant = PaldeaA03uGuideBag.method(:receive_once)
limited_bag = Class.new(PokemonBag) do
  private
  def max_pocket_size(pocket)
    pocket == 8 ? 1 : super
  end
end

exercise("stock unlimited can store another key item beside an occupied slot") do
  bag = PokemonBag.new
  need(bag.add_all(other, 1) && bag.can_add?(item, 1), "unexpected capacity in stock profile")
  need(grant.call(bag) == :added && bag.quantity(other) == 1 && bag.quantity(item) == 1, "not added once")
end

exercise("pre-owned Guide preserves exact bag state") do
  bag = PokemonBag.new
  need(bag.add_all(item, 1) && bag.add_all(other, 1), "cannot seed stock bag")
  bag.register(other)
  before = Marshal.dump(bag)
  need(grant.call(bag) == :preowned && Marshal.dump(bag) == before, "preowned bag changed")
end

exercise("actual one-slot capacity refuses without altering any pocket") do
  bag = limited_bag.new
  need(bag.add_all(other, 1) && bag.add_all(outside, 2), "cannot seed constrained bag")
  before = Marshal.dump(bag.pockets)
  need(!bag.can_add?(item, 1) && grant.call(bag) == :capacity_refused, "capacity refusal wrong")
  need(bag.quantity(item) == 0 && Marshal.dump(bag.pockets) == before, "refusal mutated bag")
end

exercise("retry after clearing only the real full slot adds one") do
  bag = limited_bag.new
  need(bag.add_all(other, 1) && bag.add_all(outside, 2), "cannot seed retry fixture")
  need(grant.call(bag) == :capacity_refused && bag.remove_all(other, 1), "retry precondition")
  need(grant.call(bag) == :added && bag.quantity(item) == 1 && bag.quantity(outside) == 2, "retry lost state")
  need(grant.call(bag) == :preowned && bag.quantity(item) == 1, "repeat granted another")
end

exercise("reconstructed in-memory bag still preserves pre-existing Guide and items") do
  bag = PokemonBag.new
  need(bag.add_all(other, 1) && bag.add_all(outside, 2) && grant.call(bag) == :added, "seed/add failed")
  ram_only = Marshal.dump(bag)
  reconstructed = Marshal.load(ram_only)
  need(grant.call(reconstructed) == :preowned && Marshal.dump(reconstructed) == ram_only,
       "retry after memory reconstruction changed bag")
end

exercise("stock allows duplicates, candidate refuses and does not repair them") do
  bag = PokemonBag.new
  need(bag.add_all(item, 1) && bag.add_all(item, 1) && bag.quantity(item) == 2, "stock duplicate fixture")
  before = Marshal.dump(bag)
  need(grant.call(bag) == :inconsistent && Marshal.dump(bag) == before, "existing duplicate rewritten")
end

puts "PALDEA_A03U_STOCK_GUIDE_BAG_OK tests=6 stock_pocket_unlimited=true constrained_test_only=true saves=0 equipment=false map=false"
