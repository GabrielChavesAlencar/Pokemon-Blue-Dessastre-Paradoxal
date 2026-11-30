# J20 optional in-person Blue rematch, not a native Phone registration.
# Do not use the Phone "next version": Blue already reserves v1 for Master.
module BlueJohtoMikeyRematch
  ACTOR = :JH_ROUTE29_MIKE
  TYPE = :YOUNGSTER
  NAME = "Johto Mikey".freeze
  RECEIPT = "route29_mikey_local_rematch_v1".freeze

  def self.action(map_id, event_id, x, y, stand_x, stand_y)
    return false unless actor_here?(map_id, event_id, x, y, stand_x, stand_y) &&
                        defined?(BlueJohtoRouteTrainers) && defined?(BlueJohtoPilot)
    state = BlueJohtoPilot.regional_state
    flags = state["johto_pilot"] if state
    original = flags["route_trainers"] if flags.is_a?(Hash)
    # Preserve the original first battle, including approach from other
    # native sides, and its own existing gates/receipt.
    unless original.is_a?(Hash) && original[ACTOR.to_s] == true
      return BlueJohtoRouteTrainers.battle(ACTOR)
    end
    return false unless eligible?(flags, stand_x, stand_y) && !@busy
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Mikey: Topa uma revanche amistosa?"))
      return false unless actor_here?(map_id, event_id, x, y, stand_x, stand_y) &&
                          BlueJohtoPilot.regional_state.equal?(state) &&
                          state["johto_pilot"].equal?(flags) && eligible?(flags, stand_x, stand_y)
      version = BlueJohtoRouteTrainers.version
      return false unless version.instance_of?(Integer) && [0, 1].include?(version)
      return false unless compiled?(version)
      previous_rules = $game_temp.battle_rules
      begin
        setBattleRule("canLose")
        result = TrainerBattle.start_core(TYPE, NAME, version)
      ensure
        # Only remove our own pending setting if the native battle failed
        # to consume the same empty rule table supplied at this entry.
        if $game_temp && $game_temp.battle_rules.equal?(previous_rules) &&
           previous_rules["canLose"] == true
          previous_rules.delete("canLose")
        end
      end
      return false unless result.instance_of?(Integer) && result == 1 &&
                          BlueJohtoPilot.regional_state.equal?(state) &&
                          state["johto_pilot"].equal?(flags)
      flags[RECEIPT] = true
      true
    ensure
      @busy = false
    end
  end

  def self.eligible?(flags, stand_x, stand_y)
    return false if flags.key?(RECEIPT) && flags[RECEIPT] != false
    return false unless $game_player.x == stand_x && $game_player.y == stand_y &&
                        !$DEBUG && $game_temp && !$game_temp.in_battle &&
                        !$game_temp.waiting_trainer && $game_temp.battle_rules.is_a?(Hash) &&
                        $game_temp.battle_rules.empty? &&
                        $PokemonGlobal && !$PokemonGlobal.partner &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        respond_to?(:setBattleRule, true) && BlueJohtoRouteTrainers.ready? &&
                        $player && $player.party.is_a?(Array) &&
                        $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? } &&
                        defined?(BlueJohtoEliteSeries)
    receipt = BlueJohtoEliteSeries.receipt(flags)
    receipt.is_a?(Hash) && receipt["party"] && BlueJohtoEliteSeries.champion_defeated?
  end

  def self.compiled?(version)
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        BlueJohtoRouteTrainers::TEAMS[ACTOR] == [TYPE, NAME]
    trainer = GameData::Trainer.try_get(TYPE, NAME, version)
    trainer && trainer.id == [TYPE, NAME, version]
  end

  def self.actor_here?(map_id, event_id, x, y, stand_x, stand_y)
    return false unless [map_id, event_id, x, y, stand_x, stand_y].all? { |n| n.instance_of?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |n| n >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    event = $game_map.events[event_id]
    return false unless event && event.id == event_id && event.name == ACTOR.to_s &&
                        event.x == x && event.y == y && $game_player.pbFacingEvent(true).equal?(event)
    commands = event.list if event.respond_to?(:list)
    script = "BlueJohtoMikeyRematch.action(#{map_id},#{event_id},#{x},#{y},#{stand_x},#{stand_y})"
    commands.is_a?(Array) && commands.length == 2 && commands[0].code == 355 &&
      commands[0].parameters == [script] && commands[1].code == 0
  end

  private_class_method :eligible?, :compiled?, :actor_here?
end
