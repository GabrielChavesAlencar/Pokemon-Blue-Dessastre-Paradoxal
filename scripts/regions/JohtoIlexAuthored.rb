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

  # An optional scene on the already open trail. No independent transfer,
  # follower hook, global progress or tie to the later Ecruteak invitation.
  def self.kimono_guide(map_id, eid, x, y)
    flags = context(map_id)
    return false unless flags && !flags.frozen? && flags["ilex_entered"] == true &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    actor = kimono_actor(map_id, eid, x, y)
    return false unless actor && ($game_player.x - x).abs + ($game_player.y - y).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(actor)
    ledger = flags["ilex_kimono_route"]
    if ledger == [map_id, "DONE"]
      hide(map_id, eid, actor)
      return false
    end
    return false unless !flags.key?("ilex_kimono_route") || ledger == [map_id, "GUIDING"]
    unless flags["ilex_authored_tree_cut"] == true
      pbMessage(_INTL("Kimono Girl: Parece que a saída está do outro lado daquela árvore."))
      return false
    end
    if ledger == [map_id, "GUIDING"]
      pbMessage(_INTL("Kimono Girl: Vou observar a trilha enquanto você confirma a saída ao norte."))
      return true
    end
    return false unless pbConfirmMessage(_INTL("Kimono Girl: Pode me indicar o caminho para a Rota 34?"))
    flags["ilex_kimono_route"] = [map_id, "GUIDING"]
    face(actor, 4)
    pbMessage(_INTL("Kimono Girl: Obrigada. Vou olhar por onde você passar."))
    true
  end

  def self.kimono_actor(map_id, eid, x, y)
    return nil unless [map_id, eid, x, y].all? { |value| value.is_a?(Integer) }
    actor = event_named(eid, "JH_ILEX_KIMONO_GUIDE")
    return nil unless actor && [actor.x, actor.y] == [x, y]
    cmds = actor.list
    script = "BlueJohtoIlexAuthored.kimono_guide(#{map_id},#{eid},#{x},#{y})"
    return nil unless cmds.is_a?(Array) && cmds.size == 2 && cmds.all? &&
                      cmds[0].code == 355 && cmds[0].parameters == [script] && cmds[1].code == 0
    actor
  end

  def self.exit_north(source, target, x, y, direction, kimono_id = nil, kx = nil, ky = nil)
    flags = context(source)
    return false unless flags && flags["ilex_authored_tree_cut"]
    guiding = false
    if !flags.frozen? && flags["ilex_kimono_route"] == [source, "GUIDING"] &&
       $game_self_switches && kimono_actor(source, kimono_id, kx, ky) && $game_player
      doors = $game_map.events.values.select { |event| event.name == "JH_ILEX_TO_ROUTE34" }
      guiding = doors.size == 1 && [$game_player.x, $game_player.y] == [doors[0].x, doors[0].y]
    end
    return false unless transfer(source, target, x, y, direction)
    flags["ilex_passed"] = true
    if guiding && $game_map.map_id == target && $game_player && [$game_player.x, $game_player.y] == [x, y]
      # Both one-time receipts commit before the optional closing dialogue.
      $game_self_switches[[source, kimono_id, "A"]] = true
      flags["ilex_kimono_route"] = [source, "DONE"]
      pbMessage(_INTL("Da clareira vem a voz da Kimono Girl: Obrigada por me mostrar a saída!"))
    end
    true
  end

  private_class_method :kimono_actor
end
