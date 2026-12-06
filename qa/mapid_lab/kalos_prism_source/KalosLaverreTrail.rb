# Only the trail and southern reception of Laverre; no factory/gym/next-route flags.
module BlueKalosLaverreTrail
  READY_FILE = "Data/blue-kalos-laverre-trail-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LAVERRE_TRAIL_V1_READY".freeze
  TREVOR_COMPARISON = "r14_trevor_mountain_comparison".freeze
  TREVOR_SEEN = 6
  RIVAL_RECEIPT = "r14_rival_victory".freeze
  RIVAL_VARIANTS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  TRAINERS = {nash: [:BLUE_KALOS_R14_RANGER, "Nash", "r14_nash_won"],
              anina: [:BLUE_KALOS_R14_HEX, "Anina", "r14_anina_won"]}.freeze

  def self.flags
    return nil unless defined?(BlueKalosPrismTower)
    BlueKalosPrismTower.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.route_open?
    !!(flags && ready? && defined?(BlueKalosPowerGenerator) &&
       BlueKalosPowerGenerator.power_online? && BlueKalosPrismTower.voltage_open?)
  end

  def self.route_blocked
    return unless flags
    pbMessage(_INTL("A Rota 14 só abre depois que a usina voltar a funcionar e você vencer Clemont."))
  end

  def self.rival_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && route_open? &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    marker = events[3101] if events.is_a?(Hash)
    !!(marker && marker.id == 3101 && marker.name == "KALOS_R14_TRAIL_SIGN" &&
       marker.map_id == map.map_id && [marker.x, marker.y] == [16, 22] &&
       actor.pbFacingEvent(true).equal?(marker))
  end

  def self.rival_profile(local, player)
    version = RIVAL_VARIANTS[local["starter"]]
    return nil if version.nil? || !player || !player.respond_to?(:female?)
    player.female? ? [:BLUE_KALOS_R14_RIVAL_M, "Calem", version] :
                     [:BLUE_KALOS_R14_RIVAL_F, "Serena", version]
  end

  def self.rival_battle_ready?(profile, temp)
    profile && temp && $game_temp.equal?(temp) && temp.battle_rules.empty? &&
      defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
      GameData::Trainer.exists?(*profile) && defined?(TrainerBattle) &&
      TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
      BattleCreationHelperMethods.respond_to?(:skip_battle?) && !BattleCreationHelperMethods.skip_battle?
  end

  def self.rival_available?(local, map, actor, player, profile)
    !local.key?(RIVAL_RECEIPT) && rival_contact?(local, map, actor, player) &&
      rival_profile(local, player) == profile
  end

  def self.rival_battle(local, map, actor, player)
    return false if @rival_battle_active
    profile = rival_profile(local, player)
    temp = $game_temp
    return false unless rival_available?(local, map, actor, player, profile) &&
                        rival_battle_ready?(profile, temp)
    @rival_battle_active = true
    begin
      return false unless pbConfirmMessage(_INTL("{1}: Que tal uma revanche antes de atravessar o pântano?", profile[1]))
      return false unless rival_available?(local, map, actor, player, profile) &&
                          rival_battle_ready?(profile, temp)
      setBattleRule("single", "nopartner", "canlose", "cannotrun", "outcome", -1)
      begin
        outcome = TrainerBattle.start_core(*profile)
      rescue StandardError
        temp.clear_battle_rules if $game_temp.equal?(temp)
        raise
      end
      return false unless outcome == 1 && rival_available?(local, map, actor, player, profile)
      local[RIVAL_RECEIPT] = "#{profile[1]}:#{profile[2]}"
      pbMessage(_INTL("{1}: Sua equipe cresceu bastante. Laverre fica depois da trilha, ao norte.", profile[1]))
    ensure
      @rival_battle_active = false
    end
    true
  end

  def self.trevor_dex(local, player)
    return nil unless local && flags.equal?(local) && player && $player.equal?(player) &&
                      player.has_pokedex && defined?(BlueKalosMountainDex) && defined?(pbAllRegionalSpecies) &&
                      BlueKalosMountainDex.ready? && BlueKalosMountainDex.flags.equal?(local) &&
                      local[BlueKalosMountainDex::STATUS_KEY] == true
    dex = player.pokedex
    return nil unless dex && dex.respond_to?(:seen_count) && dex.respond_to?(:seen?)
    slot = BlueKalosMountainDex.existing_slot(dex)
    return nil unless slot.is_a?(Integer) && slot >= 0 && dex.unlocked?(slot)
    count = dex.seen_count(slot)
    return nil unless count.is_a?(Integer) && count.between?(0, 151)
    [dex, slot, count, dex.seen?(:GIBLE)]
  end

  def self.trevor_offer?(local, map, actor, player)
    !local.key?(TREVOR_COMPARISON) && rival_contact?(local, map, actor, player) &&
      !!trevor_dex(local, player)
  end

  def self.trevor_compare(local, map, actor, player)
    return false if @trevor_active || local.key?(TREVOR_COMPARISON) ||
                    !rival_contact?(local, map, actor, player)
    snapshot = trevor_dex(local, player)
    return false unless snapshot
    @trevor_active = true
    begin
      dex, slot, seen, gible = snapshot
      pbMessage(_INTL("Trevor: Vamos comparar quantas espécies vimos na Pokédex de Montanha. Você viu {1}; eu vi {2}.", seen, TREVOR_SEEN))
      outcome = case seen <=> TREVOR_SEEN
                when -1
                  pbMessage(_INTL("Trevor: Desta vez eu fiquei na frente. Quero comparar de novo quando explorarmos mais."))
                  "trevor"
                when 0
                  pbMessage(_INTL("Trevor: Estamos empatados!"))
                  "tie"
                else
                  pbMessage(_INTL("Trevor: Você viu mais espécies do que eu!"))
                  "player"
                end
      pbMessage(_INTL("Trevor: Você também viu Gible!")) if gible
      return false unless !local.key?(TREVOR_COMPARISON) && rival_contact?(local, map, actor, player)
      current = trevor_dex(local, player)
      return false unless current && current[0].equal?(dex) && current[1..3] == [slot, seen, gible]
      local[TREVOR_COMPARISON] = {"seen" => seen, "result" => outcome}
    ensure
      @trevor_active = false
    end
    true
  end

  def self.trail_sign
    return false if @trevor_active || @rival_battle_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return unless local
    pbMessage(_INTL("Trilha de Laverre. Use a passarela para seguir a pé, ou explore as lagoas com Surf."))
    unless trevor_offer?(local, map, actor, player)
      return rival_battle(local, map, actor, player)
    end
    options = [_INTL("Comparar a Pokédex com Trevor")]
    profile = rival_profile(local, player)
    rival_option = rival_available?(local, map, actor, player, profile) &&
                   rival_battle_ready?(profile, $game_temp)
    options << _INTL("Desafiar o rival") if rival_option
    options << _INTL("Voltar")
    choice = pbMessage(_INTL("Encontro na entrada da Rota 14"), options, -1)
    return trevor_compare(local, map, actor, player) if choice == 0
    return rival_battle(local, map, actor, player) if rival_option && choice == 1
    false
  end

  def self.frontier
    return unless flags
    pbMessage(_INTL("Laverre. Por enquanto, só a praça de entrada está aberta. A Rota 14 fica ao sul."))
  end

  def self.toxic
    local = flags
    return false unless local && route_open? && local["r14_tm06_received"] != true
    item = GameData::Item.try_get(:TM06)
    return false unless item && item.respond_to?(:move) && item.move == :TOXIC
    return false unless pbReceiveItem(:TM06)
    local["r14_tm06_received"] = true
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && route_open?
    kind, name, win = info
    return false if local[win] == true
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local) && route_open?
    local[win] = true
    true
  end
end
