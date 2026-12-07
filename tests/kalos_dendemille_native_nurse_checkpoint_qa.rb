# frozen_string_literal: true
require "json"
require "minitest/autorun"
require "tmpdir"
require_relative "../scripts/regions/KalosDendemille"

pins = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "wrong center identity" unless pins.fetch("maps").select { |row| row.fetch("id") == 5031 }
                                       .map { |row| row.fetch("symbol") } == ["CENTRO_POKEMON_DENDEMILLE"]

module BlueKalosAutumnRoutes
  def self.flags; $clinic_flags; end
  def self.open?; $factory_safe; end
end
def _INTL(text); text; end
def pbMessage(text); $clinic_messages << text; end
def pbConfirmMessage(text); $confirm.call; end
# v21.1's native pbSetPokemonCenter writes the current location, not the nurse's.
def pbSetPokemonCenter
  $PokemonGlobal.checkpoint = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
end

class DendemilleNurseTest < Minitest::Test
  Center = BlueKalosDendemille
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:x, :y, :direction, :facing) do
    def pbFacingEvent(allowed)
      raise "must allow physical contact from the running event" unless allowed
      facing
    end
  end
  Meta = Struct.new(:checkpoint)
  Player = Struct.new(:party, :heals, :on_heal) do
    def heal_party
      self.heals += 1
      on_heal&.call
    end
  end

  def setup
    @cwd = Dir.pwd
    @tmp = Dir.mktmpdir
    Dir.chdir(@tmp)
    Dir.mkdir("Data")
    File.write(Center::READY_FILE, Center::READY_VALUE)
    @nurse = Event.new(3701, 5031, "DENDEMILLE_NURSE", 9, 4)
    $game_map = Board.new(5031, {3701 => @nurse})
    $game_player = Actor.new(9, 5, 8, @nurse)
    $player = Player.new([Object.new], 0, nil)
    $PokemonGlobal = Meta.new([5046, 1, 13, 6])
    $clinic_flags = {}
    $clinic_messages = []
    $factory_safe = true
    $confirm = -> { true }
  end

  def teardown
    Dir.chdir(@cwd)
    File.unlink(File.join(@tmp, Center::READY_FILE))
    Dir.rmdir(File.join(@tmp, "Data"))
    Dir.rmdir(@tmp)
  end

  def no_heal
    assert_equal 0, $player.heals
    assert_empty $clinic_messages
    assert_equal [5046, 1, 13, 6], $PokemonGlobal.checkpoint
  end

  def test_actual_nurse_updates_native_checkpoint_to_safe_player_tile
    assert Center.heal
    assert_equal 1, $player.heals
    assert_equal [5031, 9, 5, 8], $PokemonGlobal.checkpoint
    assert_equal 1, $clinic_messages.length
  end

  def test_same_slot_outside_center_is_refused
    $game_map.map_id = 5046
    @nurse.map_id = 5046
    $confirm = -> { flunk "outside interaction asked to heal" }
    refute Center.heal
    no_heal
  end

  def test_npc_spoof_and_remote_facing_are_refused
    $game_player.facing = @nurse.dup
    refute Center.heal
    $game_player.facing = @nurse
    $game_player.y = 7
    refute Center.heal
    no_heal
  end

  def test_clinic_closed_or_cancelled_leaves_checkpoint
    $factory_safe = false
    refute Center.heal
    $factory_safe = true
    $confirm = -> { false }
    refute Center.heal
    no_heal
  end

  def test_moving_during_confirmation_leaves_checkpoint
    $confirm = -> { $game_player.direction = 6; true }
    refute Center.heal
    no_heal
  end

  def test_party_replaced_during_confirmation_leaves_checkpoint
    $confirm = -> { $player.party[0] = Object.new; true }
    refute Center.heal
    no_heal
  end

  def test_map_change_during_heal_does_not_redirect_blackout
    $player.on_heal = -> { $game_map = Board.new(5046, {}) }
    refute Center.heal
    assert_equal 1, $player.heals
    assert_empty $clinic_messages
    assert_equal [5046, 1, 13, 6], $PokemonGlobal.checkpoint
  end

  def test_no_nested_heal_during_prompt_and_same_nurse_remains_reusable
    $confirm = -> { refute Center.heal; true }
    assert Center.heal
    $confirm = -> { true }
    assert Center.heal
    assert_equal 2, $player.heals
    assert_equal [5031, 9, 5, 8], $PokemonGlobal.checkpoint
  end
end
