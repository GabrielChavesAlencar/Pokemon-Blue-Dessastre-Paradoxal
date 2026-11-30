# Local, optional Johto move service. No global variables, flags or menu hooks.
module BlueJohtoBlackthornMoveDeleter
  # Blue safety: do not remove the party's last currently usable copy of a
  # travel move. This is a local safeguard, not a claimed HGSS/Crystal rule.
  TRAVEL_MOVES = [:CUT, :FLY, :SURF, :STRENGTH, :FLASH, :ROCKSMASH,
                  :WHIRLPOOL, :WATERFALL, :ROCKCLIMB, :DIVE].freeze

  def self.bound?(mid, eid, x, y, sx, sy)
    return false unless defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state &&
                        defined?(BlueJohtoBlackthornApproach) && BlueJohtoBlackthornApproach.arrived? &&
                        $game_map && $game_map.map_id == mid && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    npc = $game_map.events[eid]
    return false unless npc && npc.id == eid && [npc.x, npc.y] == [x, y] &&
                        [$game_player.x, $game_player.y] == [sx, sy] &&
                        (x - sx).abs + (y - sy).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(npc)
    script = "BlueJohtoBlackthornMoveDeleter.interact(#{mid},#{eid},#{x},#{y},#{sx},#{sy})"
    ops = npc.list
    ops.is_a?(Array) && ops.size == 2 && ops.all? &&
      ops[0].code == 355 && ops[0].parameters == [script] && ops[1].code == 0
  end

  def self.eligible?(mon)
    mon && !mon.egg? && !mon.shadowPokemon? && !mon.moves.frozen? &&
      mon.moves.length > 1 && mon.moves.all? { |move| move && move.id.is_a?(Symbol) }
  end

  def self.protected?(party, move)
    return false unless TRAVEL_MOVES.include?(move.id)
    party.none? do |other|
      next false unless other && !other.egg? && !other.shadowPokemon? && other.hp > 0
      other.moves.any? { |known| known && known.id == move.id && !known.equal?(move) }
    end
  end

  def self.choose(party)
    choice = nil
    pbFadeOutIn do
      scene = PokemonParty_Scene.new
      screen = PokemonPartyScreen.new(scene, party)
      screen.pbStartScene(_INTL("Qual Pokémon deve esquecer um golpe?"), false)
      begin
        slot = screen.pbChoosePokemon
        next unless slot.is_a?(Integer) && slot >= 0 && slot < party.length
        mon = party[slot]
        unless eligible?(mon)
          pbMessage(_INTL("Escolha um Pokémon que conheça pelo menos dois golpes.")) { scene.pbUpdate }
          next
        end
        index = screen.pbChooseMove(mon, _INTL("Qual golpe deve esquecer?"))
        next unless index.is_a?(Integer) && index >= 0 && index < mon.moves.length
        choice = [slot, mon, index, mon.moves[index]]
      ensure
        screen.pbEndScene
      end
    end
    choice
  end

  def self.interact(mid, eid, x, y, sx, sy)
    args = [mid, eid, x, y, sx, sy]
    return false unless bound?(*args) && $player &&
                        defined?(PokemonParty_Scene) && defined?(PokemonPartyScreen) &&
                        respond_to?(:pbFadeOutIn, true)
    party = $player.party
    unless party.any? { |mon| eligible?(mon) }
      pbMessage(_INTL("Não posso ajudar sua equipe agora. Um Pokémon deve manter pelo menos um golpe."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer que um de seus Pokémon esqueça um golpe?"))
    choice = choose(party)
    return false unless choice
    slot, mon, index, move = choice
    if protected?(party, move)
      pbMessage(_INTL("Não vou apagar a última cópia utilizável desse golpe de viagem."))
      return false
    end
    name = move.name
    return false unless pbConfirmMessage(_INTL("Fazer {1} esquecer {2}?", mon.name, name))
    return false unless bound?(*args) && $player.party.equal?(party) && party[slot].equal?(mon) &&
                        eligible?(mon) && mon.moves[index].equal?(move) && !protected?(party, move)
    return false unless mon.forget_move_at_index(index).equal?(move)
    pbMessage(_INTL("{1} esqueceu {2}.", mon.name, name))
    true
  end

  private_class_method :bound?, :eligible?, :protected?, :choose
end
