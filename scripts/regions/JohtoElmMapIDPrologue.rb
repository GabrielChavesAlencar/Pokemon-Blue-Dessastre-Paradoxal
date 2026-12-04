# frozen_string_literal: true
# Future Johto-only adapter. Nothing is loaded or bound by the current installer.
module BlueJohtoElmMapIDPrologue
  ACTORS = {
    "JH_NPC_ELM"=>[[10,4].freeze,"NPC_HGSS_Professor_Elm"].freeze,
    "JH_STARTER_CHIKORITA"=>[[7,7].freeze,"Object_Ball"].freeze,
    "JH_STARTER_CYNDAQUIL"=>[[10,7].freeze,"Object_Ball"].freeze,
    "JH_STARTER_TOTODILE"=>[[13,7].freeze,"Object_Ball"].freeze
  }.freeze
  STARTERS = [:CHIKORITA,:CYNDAQUIL,:TOTODILE].freeze
  FACING = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  # Explicit staging should supply immutable source-owner binding after audit.
  # No hard-coded 1074, no implicit legacy alias, no lazy runtime activation.
  def self.register(lab, actors)
    return false unless lab.instance_of?(Integer) && (1000...2000).cover?(lab) && lab != 1002 &&
                        actors.is_a?(Hash) && actors.keys.all? { |key| key.instance_of?(String) } && actors.keys.sort == ACTORS.keys.sort &&
                        actors.values.all? { |id| id.instance_of?(Integer) && id.positive? } &&
                        actors.values.uniq.size == ACTORS.size
    plan = [lab, actors.dup.freeze].freeze
    return @binding == plan if @binding
    @binding = plan
    true
  end

  def self.same_adventure
    return nil unless @binding && defined?(BlueMapIDLabRegionalStart) &&
      BlueMapIDLabRegionalStart.respond_to?(:prologue_pending?) &&
      BlueMapIDLabRegionalStart.prologue_pending?("JOHTO") == true &&
      defined?(BlueJohtoPilot) && BlueJohtoPilot.respond_to?(:regional_state)
    region = BlueJohtoPilot.regional_state
    return nil unless region.is_a?(Hash) && region["version"] == 1 &&
      region["initial"] == "JOHTO" && region["current"] == "JOHTO" &&
      $game_map && $game_map.map_id == @binding[0] && $player &&
      $player.respond_to?(:party) && $player.party.is_a?(Array) && $player.party.empty? &&
      !$player.party.frozen? && $game_player
    region
  end

  def self.actor(key, id)
    return nil unless @binding && id.instance_of?(Integer) && @binding[1][key] == id &&
                      $game_map && $game_map.map_id == @binding[0] && $game_map.events.is_a?(Hash)
    definition = ACTORS[key]
    event = $game_map.events[id]
    return nil unless definition && event && event.respond_to?(:character_name) &&
      event.name == key && event.character_name == definition[1] && [event.x,event.y] == definition[0] &&
      event.trigger == 0
    d = FACING[$game_player.direction]
    return nil unless d && [$game_player.x+d[0],$game_player.y+d[1]] == definition[0]
    event
  end

  def self.elm(id)
    world = same_adventure
    ev = world && actor("JH_NPC_ELM",id)
    if world && world.key?("johto_pilot")
      flags = world["johto_pilot"]
      return false unless flags.is_a?(Hash) && !flags.frozen? && !flags.key?("starter") && !flags.key?("starter_received")
    end
    return false unless ev && !@busy
    # Reuse the existing Elm introduction on the pending empty-team path only.
    avatar, player = $game_player, $player
    @busy = true
    begin
      result = BlueJohtoPilot.elm
      result == true && same_adventure.equal?(world) && actor("JH_NPC_ELM",id).equal?(ev) &&
        $game_player.equal?(avatar) && $player.equal?(player)
    ensure
      @busy = false
    end
  end

  def self.ball(species, id)
    return false unless STARTERS.include?(species)
    world = same_adventure
    key = "JH_STARTER_#{species}"
    ev = world && actor(key,id)
    old = world && world["johto_pilot"]
    return false unless ev && !@busy && old.is_a?(Hash) && !old.frozen? &&
      old["elm_intro"] == true && !old.key?("starter") && !old.key?("starter_received") &&
      defined?(GameData::Species) && GameData::Species.respond_to?(:try_get) && defined?(Pokemon) &&
      defined?(pbAddToPartySilent) && BlueMapIDLabRegionalStart.respond_to?(:record_prologue_starter!)
    spec = GameData::Species.try_get(species)
    return false unless spec && spec.id == species
    avatar, player, party = $game_player, $player, $player.party
    @busy = true
    committed = false
    mon = nil
    begin
      return false unless pbConfirmMessage(_INTL("Escolher {1} como seu parceiro?",spec.name)) &&
        same_adventure.equal?(world) && actor(key,id).equal?(ev) && $game_player.equal?(avatar) &&
        $player.equal?(player) && player.party.equal?(party) && world["johto_pilot"].equal?(old) &&
        !old.frozen? && old["elm_intro"] == true && !old.key?("starter") && !old.key?("starter_received")
      mon = Pokemon.new(species,5,player)
      return false unless pbAddToPartySilent(mon) == true && party.length == 1 && party.first.equal?(mon) &&
        $player.equal?(player) && player.party.equal?(party) && $game_player.equal?(avatar) &&
        BlueJohtoPilot.regional_state.equal?(world) && world["johto_pilot"].equal?(old) &&
        actor(key,id).equal?(ev) && mon.species == species && mon.level == 5
      return false unless BlueMapIDLabRegionalStart.record_prologue_starter!("JOHTO",mon) == true
      old["starter"] = species.to_s
      old["starter_received"] = true
      committed = true
      true
    ensure
      party.pop if !committed && mon && party.length == 1 && party.first.equal?(mon)
      @busy = false
    end
  end
end
