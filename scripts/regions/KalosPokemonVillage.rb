# The encounter takes place at the village event, not at Snowbelle's gate.
module BlueKalosPokemonVillage
  READY_FILE = "Data/blue-kalos-pokemon-village-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_POKEMON_VILLAGE_V1_READY".freeze
  MET = "kalos_village_wulfric_met".freeze
  WULFRIC = [5160, 4701, "VILLAGE_WULFRIC", 17, 9].freeze
  PRESENTS = {
    furfrou: [[:CHOPLEBERRY], "kalos_village_chople_received"],
    fletchling: [[:PRETTYWING, :PRETTYFEATHER], "kalos_village_pretty_wing_received"]
  }.freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    return nil unless ready? && defined?(BlueKalosSnowbelleApproach)
    BlueKalosSnowbelleApproach.flags
  end

  def self.wulfric_met?
    local = flags
    !!(local && local[MET] == true)
  end

  def self.south_post
    return BlueKalosSnowbelleApproach.closed unless flags
    pbMessage(_INTL("Ao sul começa o Bosque Sinuoso. A trilha seca leva à Vila Pokémon."))
  end

  def self.forest_entry
    return unless flags
    pbMessage(_INTL("Bosque Sinuoso. Para chegar à vila, siga a trilha que vira a oeste depois da pedra."))
  end

  def self.forest_middle
    return unless flags
    pbMessage(_INTL("A clareira da vila fica a sudoeste. Se quiser voltar à cidade, suba pelo lado leste."))
  end

  def self.forest_village
    return unless flags
    pbMessage(_INTL("A Vila Pokémon fica logo a oeste. Caminhe com calma para não assustar os moradores."))
  end

  def self.village_post
    return unless flags
    pbMessage(_INTL("Vila Pokémon. A única trilha de volta passa pelo bosque a leste."))
  end

  def self.wulfric_contact?(local, map, actor, trainer, npc)
    return false unless local && flags.equal?(local) && map && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        trainer && $player.equal?(trainer) && npc
    id, slot, name, x, y = WULFRIC
    return false unless map.map_id == id && map.respond_to?(:events) && map.events.is_a?(Hash)
    return false unless map.events[slot].equal?(npc) && npc.id == slot && npc.map_id == id &&
                        npc.name == name && [npc.x, npc.y] == [x, y] &&
                        actor.pbFacingEvent(true).equal?(npc)
    dx, dy = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[actor.direction]
    dx && [actor.x + dx, actor.y + dy] == [x, y]
  end

  def self.meet_wulfric
    return false if @meeting
    local, map, actor, trainer = flags, $game_map, $game_player, $player
    events = map.events if map && map.respond_to?(:events)
    npc = events[WULFRIC[1]] if events.is_a?(Hash)
    context = [local, map, actor, trainer, npc]
    return false unless wulfric_contact?(*context)
    if local[MET] == true
      pbMessage(_INTL("Wulfric: Fique à vontade para conhecer os Pokémon. Vou continuar cuidando da clareira."))
      return false
    end
    @meeting = true
    begin
      pbMessage(_INTL("Wulfric: Sou Wulfric, de Snowbelle. Estes Pokémon vêm para cá quando precisam de um lugar tranquilo."))
      return false unless wulfric_contact?(*context)
      pbMessage(_INTL("Wulfric: Deixe que eles cheguem perto no próprio ritmo. Se quiser voltar à cidade, a trilha fica a leste."))
      return false unless wulfric_contact?(*context) && local[MET] != true
      local[MET] = true
      true
    ensure
      @meeting = false
    end
  end

  private_class_method :wulfric_contact?

  def self.present(kind)
    local = flags
    spec = PRESENTS[kind]
    return false unless local && spec && local[MET] == true
    items, receipt = spec
    return false if local[receipt] == true
    item = items.find { |id| GameData::Item.try_get(id) }
    return false unless item && pbReceiveItem(item)
    local[receipt] = true
    true
  end
end
