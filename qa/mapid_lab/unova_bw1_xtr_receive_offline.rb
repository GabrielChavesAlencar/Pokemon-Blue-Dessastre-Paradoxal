# OFFLINE TEST ONLY. No RGSS launch, native registry, mounted maps, or save files.
require "json"
require "base64"
INPUT = JSON.parse(STDIN.read)
SPEC = INPUT.fetch("candidate")
KEY = :XTRANSCEIVER
MOM = "UNOVA_U07_MOM_XTRANSCEIVER"
CHAIN = %w[UNOVA_U07_STARTER_GIFT UNOVA_U07_BIANCA_FIRST_BATTLE UNOVA_U07_CHEREN_FIRST_BATTLE].freeze
STARTER = "UNOVA_BW1_CHOSEN_STARTER"
N_KEY = "UNOVA_U07_N_FIRST_BATTLE"
MAP = Struct.new(:map_id)
COORD = Struct.new(:x, :y, :direction)
PLAYER = Struct.new(:has_running_shoes)
RUN = Struct.new(:runstyle)

def check(ok, message)
  raise message unless ok
end

# Select only the named exact Ruby methods and owner from the pinned archive,
# parsed by Ruby itself; no other stock engine code is evaluated.
def exact_method(source, owners, name, kind)
  found = []
  visit = lambda do |node, current|
    return unless node.is_a?(RubyVM::AbstractSyntaxTree::Node)
    case node.type
    when :MODULE, :CLASS
      owner = node.children.first
      return unless owner && [:COLON2, :COLON3].include?(owner.type)
      visit.call(node.children.last, current + [owner.children.last])
      return
    when :DEFN, :DEFS
      n = node.children[kind == :DEFN ? 0 : 1]
      if node.type == kind && n == name && current == owners
        found << source.lines[(node.first_lineno - 1)..(node.last_lineno - 1)].join
      end
      return
    end
    node.children.each { |child| visit.call(child, current) }
  end
  visit.call(RubyVM::AbstractSyntaxTree.parse(source), [])
  check(found.length == 1, "missing or ambiguous #{owners}##{name} (#{kind})")
  found.first
end

def graft(owner, key, owner_path, names, kind)
  names.each do |name|
    source = exact_method(INPUT.fetch(key), owner_path, name, kind)
    owner.class_eval(source, "exact-donor:#{key}/#{name}", 1)
  end
end

module Settings
  # Deliberately one slot for every pocket in QA to reach add=false. Not game config.
  BAG_MAX_PER_SLOT = 1
  BAG_MAX_POCKET_SIZE = [1] * 9
  BAG_POCKET_AUTO_SORT = [false] * 9
  def self.bag_pocket_names
    ["not tested"] * 7 + ["Key Items", "not tested"]
  end
end
module FixtureProgress
  def self.seed
    $PokemonGlobal = Object.new
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,
      { STARTER => "TEPIG", N_KEY => true, "QA_UNRELATED" => "unchanged" }.merge(CHAIN.to_h { |k| [k, true] }))
    $player = PLAYER.new(false)
  end
end
module GameData
  class Item
    class Payload
      attr_reader :id, :pocket
      def initialize(id, pocket, name, test_plural)
        @id, @pocket, @name, @test_plural = id, pocket, name, test_plural
      end
      def name; @name; end
      def name_plural; @test_plural; end
      def move; nil; end
      def is_machine?; false; end
      def is_key_item?; true; end
    end
    FAKE_X = Payload.new(KEY, Integer(SPEC.fetch("Pocket")), SPEC.fetch("Name"), "Xtransceivers")
    FAKE_OTHER = Payload.new(:TOWNMAP, FAKE_X.pocket, "Town Map", "Town Maps")
    def self.try_get(key)
      return key if key.equal?(FAKE_X) || key.equal?(FAKE_OTHER)
      return FAKE_X if key == KEY
      return FAKE_OTHER if key == :TOWNMAP
      nil
    end
    def self.get(key); try_get(key) or raise "not part of the fixture"; end
  end
end
class PokemonBag
  def initialize
    @pockets = Array.new(10) { [] }
  end
end
module ItemStorageHelper
end
module BlueUnovaBiancaScene
end
module BlueUnovaFirstN
  DONE = N_KEY
end
module BlueUnovaMomXtransceiver
  DONE = MOM
end
graft(GameData::Item, "items", [:GameData, :Item], [:icon_filename], :DEFS)
# Apply the exact stock singular/plural portion selection to an inert payload.
graft(GameData::Item::Payload, "items", [:GameData, :Item], [:portion_name, :portion_name_plural], :DEFN)
graft(PokemonBag, "bag", [:PokemonBag], [:pocket_names], :DEFS)
graft(PokemonBag, "bag", [:PokemonBag], [:quantity, :add, :remove, :max_pocket_size], :DEFN)
graft(ItemStorageHelper, "storage", [:ItemStorageHelper], [:quantity, :add, :remove], :DEFS)
graft(Object, "gift", [], [:pbReceiveItem], :DEFN)
graft(String, "string", [:String], [:starts_with_vowel?], :DEFN)
graft(BlueUnovaBiancaScene, "scene", [:BlueUnovaBiancaScene], [:progress], :DEFS)
eval(INPUT.fetch("shoes"), TOPLEVEL_BINDING, "pinned-author-route2-shoes.rb", 1)

def pbResolveBitmap(name)
  $bitmap_probes << name
  name == "Graphics/Items/000" ? "#{name}.png" : nil
end
def _INTL(string, *parameters)
  string.gsub(/\{(\d+)\}/) { parameters.fetch(Regexp.last_match[1].to_i - 1) }
end
def pbMessage(message)
  $notices << message
end

def progress
  BlueUnovaBiancaScene.progress
end

def slot_messages
  $notices.grep(/put.*Xtransceiver.*pocket/i)
end

module OfflineGift
  # Disposable witness adapter, not a game event. Preexisting possession is not proof of an actual gift.
  def self.request
    return false unless progress[STARTER] == "TEPIG" && CHAIN.all? { |k| progress[k] == true }
    return false if progress.key?(MOM) || $bag.quantity(KEY) != 0
    return false unless pbReceiveItem(KEY, 1) == true && $bag.quantity(KEY) == 1
    progress[MOM] = true
  end
end

$notices = []
$bitmap_probes = []
$PokemonSystem = RUN.new(1)
report = {pid: Process.pid}
case INPUT.fetch("mode")
when "exercise"
  check(GameData::Item.icon_filename(KEY) == "Graphics/Items/000" &&
    $bitmap_probes == ["Graphics/Items/XTRANSCEIVER"] &&
    pbResolveBitmap("Graphics/Items/000") == "Graphics/Items/000.png",
    "stock non-machine fallback path not used")
  check(GameData::Item::FAKE_X.portion_name == "Xtransceiver" &&
    GameData::Item::FAKE_X.portion_name_plural == "Xtransceivers", "stock portion naming changed")
  FixtureProgress.seed
  $bag = PokemonBag.new
  check($bag.add(:TOWNMAP, 1) && $bag.quantity(:TOWNMAP) == 1, "cannot occupy the exact stock pocket")
  initial = progress.dup
  check(!OfflineGift.request && progress == initial && $bag.quantity(KEY) == 0 &&
        $bag.quantity(:TOWNMAP) == 1 && slot_messages.empty?, "false receipt on the actual failed add")
  # Initial 'obtained' narration is not the conditional bag placement or durable receipt.
  report[:stock_pre_add_narration] = $notices.any? { |t| t.include?("You obtained") }
  $game_map, $game_player = MAP.new(4047), COORD.new(18, 31, 8)
  check(!BlueUnovaRoute2Shoes.play && !$player.has_running_shoes,
        "physical shoes accepted a profile before successful item receipt")
  check($bag.remove(:TOWNMAP, 1), "failed to create one empty slot")
  check($bag.add(KEY, 1) && !OfflineGift.request && progress == initial &&
        $bag.quantity(KEY) == 1 && $bag.remove(KEY, 1), "pre-owned stock count was wrongly treated as a new grant")
  $notices.clear
  check(OfflineGift.request && $bag.quantity(KEY) == 1 &&
        slot_messages.length == 1 && progress == initial.merge(MOM => true) &&
        $notices.none? { |m| m.include?("Xtransceivers") },
        "true receipt missing or singular drift")
  count = $notices.length
  check(!OfflineGift.request && $notices.length == count && $bag.quantity(KEY) == 1,
        "new gift managed to repeat")
  report.update(full_bag_failed_without_receipt:true, singular_for_one:true, placeholder_checked:true,
                successful_retry:true, duplicate_refused:true, preowned_refused:true, no_shoes_before_receipt:true)
  report[:disposable_snapshot] = Base64.strict_encode64(Marshal.dump([$bag, $PokemonGlobal, $player]))
when "relaunch"
  # The Python parent only provides bytes made by the freshly spawned exercise fixture.
  $bag, $PokemonGlobal, $player = Marshal.load(Base64.strict_decode64(INPUT.fetch("disposable_snapshot")))
  before = progress.dup
  check(before[MOM] == true && $bag.quantity(KEY) == 1 && !OfflineGift.request && $notices.empty? &&
        progress == before, "reconstructing the QA bag lost the one-time gift")
  cue = BlueUnovaRoute2Shoes
  $game_map, $game_player = MAP.new(4047), COORD.new(18, 32, 8)
  check(!cue.play && !$player.has_running_shoes && progress == before, "shoes granted off the authored touch")
  $game_player.y = 31
  progress[N_KEY] = false
  check(!cue.play && !$player.has_running_shoes && !progress.key?(cue::DONE), "shoes bypassed N")
  progress[N_KEY] = true
  check(cue.play && !cue.play && $player.has_running_shoes &&
        progress == before.merge(cue::DONE => true) && $PokemonSystem.runstyle == 1 &&
        $notices == [cue::GIFT] && $bag.quantity(KEY) == 1, "authored shoes gate or run preference was changed")
  report.update(restore_retains_receipt:true, gift_replay_rejected:true,
                shoes_requires_n_and_authored_tile:true, shoes_granted_once:true, run_preference_kept:true)
else
  raise "invalid isolated test mode"
end
report[:bag_qty] = $bag.quantity(KEY)
puts JSON.generate(report)
