# Source-only Dendemille services; no Frost Cavern, R17, or other exits.
module BlueKalosDendemille
  READY_FILE = "Data/blue-kalos-dendemille-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_DENDEMILLE_V1_READY".freeze
  CENTER = 5031
  NURSE_ID = 3701
  NURSE_NAME = "DENDEMILLE_NURSE".freeze
  NURSE_TILE = [9, 4].freeze
  STOCK = [:POKEBALL, :GREATBALL, :ULTRABALL, :SUPERPOTION, :HYPERPOTION,
           :REVIVE, :FULLHEAL, :ESCAPEROPE, :SUPERREPEL].freeze

  def self.flags
    return nil unless defined?(BlueKalosAutumnRoutes)
    BlueKalosAutumnRoutes.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && BlueKalosAutumnRoutes.open?)
  end

  def self.blocked
    return unless flags
    pbMessage(_INTL("A entrada de Dendemille permanece fechada até a normalização da fábrica."))
  end

  def self.r15_post
    return unless flags
    return blocked unless open?
    pbMessage(_INTL("Dendemille a leste. A saída sul segue para a Rota 16. O Hotel Perdido fica na trilha da encosta."))
  end

  def self.town_sign
    return unless flags
    pbMessage(_INTL("Praça do Moinho. A oeste fica a Rota 15. Centro Pokémon ao norte e Casa de Golpes do outro lado da praça."))
  end

  def self.north_post
    return unless flags
    pbMessage(_INTL("A trilha de montanha está fechada. Volte pela praça."))
  end

  def self.east_post
    return unless flags
    pbMessage(_INTL("A estrada leste está interditada. A saída aberta fica do outro lado da praça, para a Rota 15."))
  end

  def self.nurse_at(map)
    return nil unless map && map.map_id == CENTER && map.respond_to?(:events)
    rows = map.events
    nurse = rows[NURSE_ID] if rows.is_a?(Hash)
    nurse if nurse && nurse.id == NURSE_ID && nurse.map_id == CENTER && nurse.name == NURSE_NAME &&
             [nurse.x, nurse.y] == NURSE_TILE
  end

  def self.heal_contact?(local, map, actor, player, metadata, nurse, pose, party, members)
    return false unless local && flags.equal?(local) && open? && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && player && $player.equal?(player) &&
                        metadata && $PokemonGlobal.equal?(metadata) && nurse && nurse_at(map).equal?(nurse) &&
                        actor.respond_to?(:pbFacingEvent) && actor.pbFacingEvent(true).equal?(nurse) &&
                        [actor.x, actor.y, actor.direction] == pose && player.party.equal?(party) &&
                        party.length == members.length && party.zip(members).all? { |now, before| now.equal?(before) }
    dx, dy = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[pose[2]]
    dx && [pose[0] + dx, pose[1] + dy] == NURSE_TILE
  end

  def self.heal
    return false if @healing
    local, map, actor, player, metadata = flags, $game_map, $game_player, $player, $PokemonGlobal
    nurse = nurse_at(map)
    return false unless actor && player && nurse && metadata && !player.party.empty?
    pose = [actor.x, actor.y, actor.direction]
    party = player.party
    context = [local, map, actor, player, metadata, nurse, pose, party, party.dup]
    return false unless heal_contact?(*context)
    @healing = true
    begin
      return false unless pbConfirmMessage(_INTL("Quer recuperar os Pokémon da sua equipe?"))
      return false unless heal_contact?(*context)
      player.heal_party
      return false unless heal_contact?(*context)
      # Essentials uses the current map and pose for the blackout return.
      # Never invoke it from a different map/context after the dialog.
      pbSetPokemonCenter
      pbMessage(_INTL("Seus Pokémon estão recuperados."))
      true
    ensure
      @healing = false
    end
  end

  private_class_method :nurse_at, :heal_contact?

  def self.pc
    return false unless open? && $PokemonStorage
    pbPokeCenterPC
    true
  end

  def self.mart
    return false unless open? && $bag
    available = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if available.empty?
    pbPokemonMart(available)
    true
  end

  def self.milk
    return false unless open? && $bag && GameData::Item.try_get(:MOOMOOMILK)
    pbPokemonMart([:MOOMOOMILK], _INTL("Que tal um leite fresco para o caminho?"), true)
    true
  end

  def self.pick_mon(prompt)
    return nil unless open? && $player
    party = $player.party.reject { |mon| !mon || mon.egg? || mon.shadowPokemon? }
    if party.empty?
      pbMessage(_INTL("Não há um Pokémon apto na equipe."))
      return nil
    end
    index = pbMessage(prompt, party.map(&:name) + [_INTL("Voltar")], -1)
    return nil unless index.is_a?(Integer) && index >= 0 && index < party.length
    mon = party[index]
    return nil unless open? && $player.party.any? { |member| member.equal?(mon) }
    mon
  end

  # Mirror the installed move reminder's opt-in without opening another UI
  # or widening the level-up list when the setting/accessor is unavailable.
  def self.relearnable_moves(mon)
    return [] unless mon && !mon.egg? && !mon.shadowPokemon?
    at_level = mon.getMoveList.select { |level, _| level <= mon.level }.map { |_, id| id }
    recorded = []
    if defined?(Settings::MOVE_RELEARNER_CAN_TEACH_MORE_MOVES) &&
       Settings::MOVE_RELEARNER_CAN_TEACH_MORE_MOVES == true && mon.respond_to?(:first_moves)
      first = mon.first_moves
      recorded = first if first.is_a?(Array)
    end
    (recorded + at_level).uniq.reject { |id| mon.hasMove?(id) }
                         .map { |id| GameData::Move.try_get(id) }.compact
  end

  def self.remind
    local, player, bag = flags, $player, $bag
    return false unless open? && local && player && bag && GameData::Item.try_get(:HEARTSCALE)
    unless bag.has?(:HEARTSCALE)
      pbMessage(_INTL("Traga uma Escama de Coração para reaprender um golpe."))
      return false
    end
    mon = pick_mon(_INTL("Qual Pokémon quer reaprender um golpe?"))
    return false unless mon
    moves = relearnable_moves(mon)
    if moves.empty?
      pbMessage(_INTL("Este Pokémon não tem golpes disponíveis para reaprender."))
      return false
    end
    index = pbMessage(_INTL("Qual golpe deseja reaprender?"), moves.map(&:name) + [_INTL("Voltar")], -1)
    return false unless index.is_a?(Integer) && index >= 0 && index < moves.length
    move = moves[index]
    return false unless pbConfirmMessage(_INTL("Reaprender {1} por uma Escama de Coração?", move.name))
    return false unless open? && flags.equal?(local) && $player.equal?(player) && $bag.equal?(bag) &&
                        player.party.any? { |pkmn| pkmn.equal?(mon) } &&
                        relearnable_moves(mon).any? { |entry| entry.id == move.id }
    return false unless bag.remove(:HEARTSCALE, 1)
    begin
      pbLearnMove(mon, move.id)
    ensure
      unless mon.hasMove?(move.id) || bag.add(:HEARTSCALE, 1)
        raise "Dendemille: failed to return reserved Heart Scale"
      end
    end
    mon.hasMove?(move.id)
  end

  def self.forget
    mon = pick_mon(_INTL("Qual Pokémon quer esquecer um golpe?"))
    return false unless mon
    if mon.moves.length <= 1
      pbMessage(_INTL("Não posso apagar o único golpe do Pokémon."))
      return false
    end
    moves = mon.moves.dup
    index = pbMessage(_INTL("Qual golpe deseja esquecer?"), moves.map(&:name) + [_INTL("Voltar")], -1)
    return false unless index.is_a?(Integer) && index >= 0 && index < moves.length
    move = moves[index]
    return false unless pbConfirmMessage(_INTL("Fazer {1} esquecer {2}?", mon.name, move.name))
    return false unless open? && $player.party.any? { |pkmn| pkmn.equal?(mon) } &&
                        mon.moves.length > 1 && mon.moves[index].equal?(move)
    mon.forget_move_at_index(index)
    pbMessage(_INTL("{1} esqueceu {2}.", mon.name, move.name))
    true
  end
end
