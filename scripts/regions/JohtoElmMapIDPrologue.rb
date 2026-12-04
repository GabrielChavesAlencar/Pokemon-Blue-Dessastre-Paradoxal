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
  EXIT_AT = [9,12].freeze
  EXIT_TO = [1002,5,22,2].freeze

  # Explicit staging should supply immutable source-owner binding after audit.
  # No hard-coded 1074, no implicit legacy alias, no lazy runtime activation.
  def self.register(lab, actors)
    return false unless lab.instance_of?(Integer) && (1000...2000).cover?(lab) && lab != 1002 &&
                        actors.is_a?(Hash) && actors.keys.all? { |key| key.instance_of?(String) } && actors.keys.sort == ACTORS.keys.sort &&
                        actors.values.all? { |id| id.instance_of?(Integer) && id.positive? } &&
                        actors.values.uniq.size == ACTORS.size
    plan = [lab, actors.dup.freeze].freeze
    return false if @binding && @binding != plan
    @binding ||= plan
    # Source-only fixtures don't have a Scene_Map; the staged game does.
    if defined?(Scene_Map) && Scene_Map.method_defined?(:transfer_player)
      Scene_Map.prepend(PhysicalExit) unless Scene_Map.ancestors.include?(PhysicalExit)
    end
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
  def self.exit_partner
    return nil unless defined?(BlueMapIDLabRegionalStart) && defined?(BlueJohtoPilot) &&
      $player && $player.party.is_a?(Array) && $player.party.length == 1 &&
      BlueMapIDLabRegionalStart.prologue_in_progress?("JOHTO") &&
      !BlueMapIDLabRegionalStart.prologue_pending?("JOHTO")
    world = BlueJohtoPilot.regional_state
    return nil unless world.is_a?(Hash)
    partner = $player.party.first
    return nil unless partner && STARTERS.include?(partner.species) && partner.level == 5 && !partner.fainted?
    species = partner.species.to_s
    phase = world[BlueMapIDLabRegionalStart::PROLOGUE]
    flags = world["johto_pilot"]
    return nil unless phase == {"version"=>1,"region"=>"JOHTO","phase"=>"starter_received","starter"=>species} &&
      flags.is_a?(Hash) && flags["elm_intro"] == true && flags["starter_received"] == true && flags["starter"] == species
    [world,$player,partner]
  end
  private_class_method :exit_partner

  # Essentials v21.1 command_201 queues its direct destination, increments the
  # interpreter index, and yields before Scene_Map#transfer_player. Capture
  # only that authored event and discard the ticket when the engine returns.
  def self.exit_ticket(scene)
    return nil unless @binding && $scene.equal?(scene) && $game_map &&
      $game_map.map_id == @binding[0] && $game_player && $game_temp &&
      $game_temp.player_transferring == true && defined?(pbMapInterpreter) &&
      [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,
       $game_temp.player_new_direction] == EXIT_TO
    interpreter = pbMapInterpreter
    return nil unless interpreter && interpreter.running?
    door = interpreter.get_self
    return nil unless door && door.equal?($game_map.events[door.id]) &&
      [door.x,door.y] == EXIT_AT && [1,2].include?(door.trigger)
    player_xy = [$game_player.x,$game_player.y]
    delta = FACING[$game_player.direction]
    return nil unless player_xy == EXIT_AT ||
      (delta && [player_xy[0]+delta[0],player_xy[1]+delta[1]] == EXIT_AT)
    commands = interpreter.instance_variable_get(:@list)
    following = interpreter.instance_variable_get(:@index)
    return nil unless commands.is_a?(Array) && commands.equal?(door.list) && following.is_a?(Integer) &&
      following.positive? && following < commands.length
    transfer = commands[following-1]
    return nil unless transfer && transfer.code == 201 && transfer.parameters.is_a?(Array) &&
      transfer.parameters.length == 6 && transfer.parameters[0,5] == [0,*EXIT_TO] &&
      [0,1].include?(transfer.parameters[5])
    party = exit_partner
    party && [scene,$game_temp,$game_player,*party].freeze
  end

  def self.finish_exit(scene,ticket)
    return false unless ticket && $scene.equal?(scene) && $game_map &&
      $game_temp && $game_temp.player_transferring == false && $game_player &&
      [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction] == EXIT_TO
    party = exit_partner
    return false unless party
    current = [scene,$game_temp,$game_player,*party]
    return false unless current.zip(ticket).all? { |observed,original| observed.equal?(original) }
    BlueMapIDLabRegionalStart.finish_prologue!("JOHTO") == true
  end

  module PhysicalExit
    def transfer_player(*args, &block)
      ticket = BlueJohtoElmMapIDPrologue.exit_ticket(self)
      result = super
      BlueJohtoElmMapIDPrologue.finish_exit(self,ticket) if ticket
      result
    end
  end
end
