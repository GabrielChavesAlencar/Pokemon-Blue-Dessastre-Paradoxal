# Execute the generated body before the previous exact Game.load QA checks.
# Do not execute the file-backed Auto Multi Save menu or read any profiles.
root, branch_file, previous_fixture = ARGV
branch = File.read(branch_file)
source = File.read(previous_fixture)
anchor = "Game.load($expected_prepared)\nremaining = source.keys - boot"
raise "stock proof insertion boundary drifted" unless source.scan(anchor).length == 1

module MountainDexContinueQA
  def self.prepare_selected(save)
    $continue_trace << :preflight
    result = try_prep(save, $continue_table, $continue_registry)
    $expected_prepared = result
    $continue_trace << :approved_memory
    result
  end
end

class SelectedContinueFixture
  attr_reader :save, :selected_file, :prompts, :closed
  def initialize(save)
    @save_data = @save = save
    @scene = self
    @selected_file = :UNCHANGED_SYNTHETIC_SLOT
    @prompts = @closed = 0
  end
  def pbEndScene
    @closed += 1
    $continue_trace << :closed
  end
  def pbPlayBuzzerSE
    $continue_trace << :refused_buzzer
  end
end

wrapper = <<~CODE
  def run
    cmd_continue = 0
    loop do
      @prompts += 1
      command = @prompts == 1 ? cmd_continue : :existing_control
      case command
  #{branch}
      else
        return :menu_still_open
      end
    end
  end
CODE
SelectedContinueFixture.class_eval(wrapper, branch_file, 1)

class << File
  %i[open read binread write binwrite delete unlink rename].each do |name|
    alias_method :"qa_original_#{name}", name
    define_method(name) do |*args, **kwargs, &block|
      raise "unexpected filesystem I/O in Continue branch" if $qa_inside_continue
      public_send(:"qa_original_#{name}", *args, **kwargs, &block)
    end
  end
end

module ContinueCallWitness
  def load(prepared)
    $continue_trace << :stock_called
    if $qa_raise_after_close
      raise MountainDexMigrationQA::Refused, "downstream failure, not safe preflight refusal"
    end
    super
  end
end

def run_branch_trials(source, bad_global, registry, legacy, global_meta, candidate, untouched)
  $continue_table, $continue_registry = candidate, registry
  class << Game
    prepend ContinueCallWitness
  end
  class << SaveData
    %i[read_from_file get_data_from_file save_to_file get_full_path get_newest_save_slot].each do |name|
      define_method(name) { |*| raise "file-backed save/slot path entered during proof" }
    end
  end
  bad = source.merge(global_metadata: bad_global)
  rejected = SelectedContinueFixture.new(bad)
  original_cursor = bad_global.pokedexIndex.dup
  original_flags = legacy.pokedex.instance_variable_get(:@unlocked_dexes).dup
  original_loaded = registry.map(&:loaded?)
  $continue_trace = []
  $qa_inside_continue = true
  assert(rejected.run == :menu_still_open, "refused Continue cannot fall through to stock loader")
  assert(rejected.prompts == 2 && rejected.closed == 0 &&
         rejected.selected_file == :UNCHANGED_SYNTHETIC_SLOT && rejected.save.equal?(bad) &&
         $continue_trace == [:preflight, :refused_buzzer] && $events.empty? &&
         [$player, $PokemonGlobal, $scene] == untouched && bad_global.pokedexIndex == original_cursor &&
         legacy.pokedex.instance_variable_get(:@unlocked_dexes) == original_flags &&
         registry.map(&:loaded?) == original_loaded && $game_temp.regional_dexes_data.equal?(candidate) &&
         $stats.play_sessions == 7, "refusal mutated the selected slot, menu or game state")
  $continue_trace = []
  downstream = SelectedContinueFixture.new(source)
  $qa_raise_after_close = true
  begin
    downstream.run
    raise "downstream exception was swallowed by Continue preflight rescue"
  rescue MountainDexMigrationQA::Refused => e
    assert(e.message.include?("downstream failure") &&
           $continue_trace == [:preflight, :approved_memory, :closed, :stock_called] &&
           downstream.closed == 1 && $events.empty?, "downstream error was reclassified")
  ensure
    $qa_raise_after_close = false
  end
  $continue_trace = []
  good = SelectedContinueFixture.new(source)
  good.run
  assert(good.closed == 1 && good.prompts == 1 && good.save.equal?(source) &&
         $continue_trace == [:preflight, :approved_memory, :closed, :stock_called] &&
         !$expected_prepared.equal?(source) && $expected_prepared[:player].party.equal?(legacy.party) &&
         legacy.pokedex.dexes_count == 36 && global_meta.pokedexIndex[35] == 31,
         "Continue did not hand a fresh adapted copy to stock load")
  puts "KALOS_MOUNTAIN_CONTINUE_BRANCH_MEMORY_OK refusal_keeps_menu=true refusal_buzzer_once=true " \
       "slot_unchanged=true copied_before_close=true stock_once=true downstream_rescue_separate=true disk_calls=0"
ensure
  $qa_inside_continue = false
end

replacement = "run_branch_trials(source, broken, registry, legacy, global_meta, candidate, untouched)\nremaining = source.keys - boot"
ARGV.replace([root])
eval(source.sub(anchor, replacement), TOPLEVEL_BINDING, previous_fixture, 1)
