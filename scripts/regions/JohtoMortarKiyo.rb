# Optional Mt. Mortar B1F match; no hook or global progression.
module BlueJohtoMortarKiyo
  MID = 650
  NAME = "JH_MORTAR_KIYO".freeze
  TRAINER = [:BLACKBELT, "Johto Kiyo".freeze, 0].freeze
  TEAM = [[:HITMONLEE, 34].freeze, [:HITMONCHAN, 34].freeze].freeze
  WIN = "mortar_kiyo_defeated".freeze
  GIFT = "mortar_kiyo_tyrogue_received".freeze

  def self.flags
    return nil unless defined?(BlueJohtoPilot)
    regional = BlueJohtoPilot.regional_state
    value = regional && regional["johto_pilot"]
    value if value.is_a?(Hash) && !value.frozen? &&
             (!value.key?(WIN) || value[WIN] == true) &&
             (!value.key?(GIFT) || (value[GIFT] == true && value[WIN] == true))
  end

  def self.actor?(id, x, y, sx, sy)
    return false unless $game_map && $game_map.map_id == MID && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    npc = $game_map.events[id]
    return false unless npc && npc.id == id && npc.name == NAME && [npc.x, npc.y] == [x, y] &&
                        [$game_player.x, $game_player.y] == [sx, sy] &&
                        (x-sx).abs + (y-sy).abs == 1 && $game_player.pbFacingEvent(true).equal?(npc)
    call = "BlueJohtoMortarKiyo.interact(#{id},#{x},#{y},#{sx},#{sy})"
    cmds = npc.list
    cmds.is_a?(Array) && cmds.length == 2 && cmds.all? &&
      cmds[0].code == 355 && cmds[0].parameters == [call] && cmds[1].code == 0
  end

  def self.battle_ready?
    return false unless !$DEBUG && $game_temp && !$game_temp.in_battle &&
                        !$game_temp.waiting_trainer && $game_temp.battle_rules.is_a?(Hash) &&
                        $game_temp.battle_rules.empty? && $PokemonGlobal && !$PokemonGlobal.partner &&
                        $player && $player.party.any? { |mon| mon && mon.able? } &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get)
    trainer = GameData::Trainer.try_get(*TRAINER)
    trainer && trainer.id == TRAINER && trainer.pokemon.map { |p| [p[:species], p[:level]] } == TEAM
  end

  def self.give(local, args)
    return false unless local[WIN] == true && !local.key?(GIFT) && $player &&
                        $player.respond_to?(:party_full?) && defined?(GameData::Species) &&
                        GameData::Species.exists?(:TYROGUE) && respond_to?(:pbAddPokemonSilent, true)
    if $player.party_full?
      pbMessage(_INTL("Kiyo: Volte com um espaço na equipe para receber Tyrogue."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Kiyo: Você aceita treinar Tyrogue?"))
    return false unless actor?(*args) && flags.equal?(local) &&
                        !local.key?(GIFT) && !$player.party_full?
    party = $player.party
    size = party.length
    return false unless pbAddPokemonSilent(:TYROGUE, 10) == true
    tyrogue = party[size]
    return false unless party.length == size + 1 && tyrogue && tyrogue.species == :TYROGUE && tyrogue.level == 10
    local[GIFT] = true
    pbMessage(_INTL("Kiyo confiou Tyrogue à sua equipe."))
    true
  end

  def self.interact(id, x, y, sx, sy)
    args = [id, x, y, sx, sy]
    local = flags
    return false unless local && !@busy && actor?(*args)
    if local[GIFT] == true
      pbMessage(_INTL("Kiyo: Continue treinando com Tyrogue."))
      return false
    end
    @busy = true
    begin
      unless local[WIN] == true
        return false unless battle_ready? && pbConfirmMessage(_INTL("Kiyo: Quer enfrentar meu treino de luta?"))
        return false unless flags.equal?(local) && actor?(*args) && battle_ready?
        outcome = TrainerBattle.start_core(*TRAINER)
        return false unless outcome.is_a?(Integer) && outcome == 1 && flags.equal?(local) && actor?(*args)
        local[WIN] = true
      end
      give(local, args)
    ensure
      @busy = false
    end
  end

  private_class_method :flags, :actor?, :battle_ready?, :give
end
