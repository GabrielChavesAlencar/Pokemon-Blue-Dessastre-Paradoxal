# Only the optionally mounted, authored Ilex map references these handlers.
# Keep older Johto profiles/legacy Ilex handlers and all global saves intact.
module BlueJohtoIlexAuthored
  def self.progress
    return nil unless defined?(BlueJohtoGoldenrod)
    BlueJohtoGoldenrod.progress
  end

  def self.context(map_id)
    return nil unless $game_map && $game_map.map_id == map_id
    progress
  end

  def self.transfer(source, target, x, y, direction)
    return false unless context(source) && source != target
    return false unless [target, x, y, direction].all? { |value| value.is_a?(Integer) }
    return false unless (1..999).cover?(target) && x >= 0 && y >= 0 && [2, 4, 6, 8].include?(direction)
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end

  def self.enter(source, target, x, y, direction)
    flags = context(source)
    return false unless flags
    unless BlueJohtoGoldenrod.intro_complete?
      pbMessage(_INTL("Antes de entrar na floresta, vença Bugsy e o rival em Azalea."))
      return false
    end
    return false unless transfer(source, target, x, y, direction)
    BlueJohtoGoldenrod.ilex_entrance unless flags["ilex_entered"]
    true
  end

  def self.reenter(source, target, x, y, direction)
    flags = context(source)
    return false unless flags && flags["ilex_authored_tree_cut"] && flags["ilex_passed"]
    transfer(source, target, x, y, direction)
  end

  def self.woodcutter(map_id)
    flags = context(map_id)
    return false unless flags && BlueJohtoGoldenrod.intro_complete?
    return BlueJohtoGoldenrod.woodcutter unless BlueJohtoGoldenrod.forest_puzzle_complete?
    return false if flags["ilex_cut_rewarded"]
    item = defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) && GameData::Item.try_get(:HM01)
    unless item && item.respond_to?(:move) && item.move == :CUT && $bag
      pbMessage(_INTL("Lenhador: a ferramenta de Cut não está disponível ainda."))
      return false
    end
    owned = $bag.respond_to?(:has?) && $bag.has?(:HM01)
    return false unless owned || pbReceiveItem(:HM01) == true
    flags["ilex_cut_rewarded"] = true
    pbMessage(_INTL("Lenhador: obrigado! Use Cut na árvore que bloqueia o caminho ao norte."))
    true
  end

  def self.event_named(event_id, expected)
    map_event = $game_map.events[event_id] if $game_map
    return map_event if map_event && map_event.name == expected
    nil
  end

  def self.hide(map_id, event_id, evt)
    return false unless $game_self_switches
    $game_self_switches[[map_id, event_id, "A"]] = true
    evt.refresh
    true
  end

  def self.face(evt, direction)
    return unless evt.respond_to?(:set_direction)
    if evt.respond_to?(:direction_fix) && evt.respond_to?(:direction_fix=)
      fixed = evt.direction_fix
      begin
        evt.direction_fix = false
        evt.set_direction(direction)
      ensure
        evt.direction_fix = fixed
      end
    else
      evt.set_direction(direction)
    end
  end

  def self.twig(map_id, event_id, index)
    flags = context(map_id)
    return false unless flags && flags["ilex_woodcutter_met"] && [0, 1].include?(index)
    return false if BlueJohtoGoldenrod.farfetchd_captured?(index)
    event = event_named(event_id, "JH_ILEX_BIRD_#{index}")
    return false unless event
    key = "ilex_authored_twig_#{index}"
    return false if flags[key]
    flags[key] = true
    # set_direction is available on RPG Maker map characters; preserve logic
    # if a presentation-only wrapper doesn't expose the method.
    face(event, index == 0 ? 6 : 4)
    pbMessage(index == 0 ?
      _INTL("O galho estala. Farfetch'd olha para leste!") :
      _INTL("O galho estala. Farfetch'd olha para oeste!"))
    true
  end

  def self.bird(map_id, event_id, index, x, y, facing)
    flags = context(map_id)
    return false unless flags && [0, 1].include?(index) && $game_player
    event = event_named(event_id, "JH_ILEX_BIRD_#{index}")
    return false unless event
    return hide(map_id, event_id, event) if BlueJohtoGoldenrod.farfetchd_captured?(index)
    return false unless flags["ilex_woodcutter_met"]
    key = "ilex_authored_twig_#{index}"
    unless flags[key] && [$game_player.x, $game_player.y, $game_player.direction] == [x, y, facing]
      flags.delete(key)
      face(event, 2)
      pbMessage(_INTL("Farfetch'd percebeu você! Use um galho e tente chegar por trás."))
      return false
    end
    return false unless BlueJohtoGoldenrod.farfetchd(index)
    flags.delete(key)
    hide(map_id, event_id, event)
  end

  def self.cut_tree(map_id, event_id)
    flags = context(map_id)
    return false unless flags
    evt = event_named(event_id, "JH_ILEX_CUT_TREE")
    return false unless evt
    return hide(map_id, event_id, evt) if flags["ilex_authored_tree_cut"]
    tool = $bag && $bag.respond_to?(:has?) && $bag.has?(:HM01) &&
           $player && $player.respond_to?(:get_pokemon_with_move) && $player.get_pokemon_with_move(:CUT)
    unless flags["ilex_cut_rewarded"] && tool && defined?(BlueJohtoAzalea) &&
           BlueJohtoAzalea.cut_allowed?(true)
      pbMessage(_INTL("Você precisa da Insígnia Hive, de Cut e de um Pokémon que saiba o golpe."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Usar Cut para abrir a trilha?"))
    return false unless hide(map_id, event_id, evt)
    flags["ilex_authored_tree_cut"] = true
    true
  end

  # Opt-in actor in the authored corridor only. Use the native tutor so
  # eligibility, moveslot replacement, cancel and teaching stats remain stock.
  def self.headbutt_tutor(map_id, event_id, x, y)
    return false unless defined?(BlueJohtoPilot) && BlueJohtoPilot.respond_to?(:regional_state)
    record = BlueJohtoPilot.regional_state
    flags = record && record["johto_pilot"]
    return false unless flags.is_a?(Hash) && flags["ilex_entered"] == true
    return false unless $game_map && $game_map.map_id == map_id && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent) && $player && $stats
    npc = event_named(event_id, "JH_ILEX_HEADBUTT_TUTOR")
    return false unless npc && [npc.x, npc.y] == [x, y] &&
                        ($game_player.x - x).abs + ($game_player.y - y).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(npc)
    return false unless defined?(GameData::Move) && GameData::Move.exists?(:HEADBUTT) &&
                        respond_to?(:pbMoveTutorChoose, true)
    unless $player.party.any? { |mon| !mon.egg? && !mon.shadowPokemon? &&
                                       !mon.hasMove?(:HEADBUTT) && mon.compatible_with_move?(:HEADBUTT) }
      pbMessage(_INTL("Nenhum Pokémon da sua equipe pode aprender Headbutt agora."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer que eu ensine Headbutt a um dos seus Pokémon?"))
    pbMoveTutorChoose(:HEADBUTT) == true
  end

  def self.exit_north(source, target, x, y, direction)
    flags = context(source)
    return false unless flags && flags["ilex_authored_tree_cut"]
    return false unless transfer(source, target, x, y, direction)
    flags["ilex_passed"] = true
    true
  end
end
