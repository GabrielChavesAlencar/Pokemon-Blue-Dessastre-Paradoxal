# Authored theatre events; no edits to old Ecruteak readiness markers or other regions.
module BlueJohtoDanceTheater
  ROCKET = :BLUE_JOHTO_DANCE_THEATER_ROCKET
  SURF = :HM03

  def self.story
    return nil unless defined?(BlueJohtoEcruteak)
    flags = BlueJohtoEcruteak.progress
    flags if flags && flags["ecruteak_visited"] && BlueJohtoEcruteak.earned?("PLAIN")
  end

  def self.context(map_id)
    return nil unless $game_map && $game_map.map_id == map_id
    story
  end

  def self.performer(map_id)
    flags = context(map_id)
    return false unless flags
    text = flags["dance_theater_rocket_defeated"] ?
      _INTL("Artista: Obrigada! Agora podemos voltar ao ensaio.") :
      _INTL("Artista: Aquele Rocket não quer deixar o palco. Pode nos ajudar?")
    pbMessage(text)
    true
  end

  def self.hide(map_id, event_id)
    return false unless $game_map && $game_map.map_id == map_id && $game_self_switches
    ev = $game_map.events[event_id]
    return false unless ev && ev.name == "JH_DANCE_AUTHORED_ROCKET"
    $game_self_switches[[map_id, event_id, "A"]] = true
    ev.refresh
    true
  end

  def self.rocket(map_id, event_id)
    flags = context(map_id)
    return false unless flags && $game_self_switches
    ev = $game_map.events[event_id]
    return false unless ev && ev.name == "JH_DANCE_AUTHORED_ROCKET"
    return hide(map_id, event_id) if flags["dance_theater_rocket_defeated"]
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(ROCKET, "Rocket", 0) &&
           defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |pokemon| pokemon && pokemon.respond_to?(:able?) && pokemon.able? }
      pbMessage(_INTL("Rocket: Volte quando estiver pronto para a batalha."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Defender a artista e enfrentar o Rocket?"))
    return false unless TrainerBattle.start(ROCKET, "Rocket", 0) == true
    flags["dance_theater_rocket_defeated"] = true
    hide(map_id, event_id)
    pbMessage(_INTL("Rocket: Está bem! Já estou saindo do teatro."))
    true
  end

  def self.surf_item?
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(SURF)
    item && item.respond_to?(:move) && item.move == :SURF
  end

  def self.spectator(map_id)
    flags = context(map_id)
    return false unless flags
    unless flags["dance_theater_rocket_defeated"]
      pbMessage(_INTL("Espectador: O espetáculo só poderá continuar quando aquele Rocket sair."))
      return false
    end
    if flags["ecruteak_surf_rewarded"]
      pbMessage(_INTL("Espectador: A Insígnia Fog permite usar Surf fora de batalha."))
      return false
    end
    return false unless surf_item? && $bag && $bag.respond_to?(:has?)
    unless $bag.has?(SURF) || (pbReceiveItem(SURF) == true && $bag.has?(SURF))
      pbMessage(_INTL("Espectador: Libere espaço e volte. A HM de Surf continua reservada para você."))
      return false
    end
    flags["ecruteak_surf_rewarded"] = true
    pbMessage(_INTL("Espectador: Obrigado por proteger a artista! Ensine Surf e obtenha a Insígnia Fog antes de usar o golpe na água."))
    true
  end

  # For future native water events only. Never start a warp or a bridge.
  def self.field_surf_ready?
    flags = story
    return false unless flags && flags["ecruteak_surf_rewarded"] && surf_item? &&
                        BlueJohtoEcruteak.fog_earned? && $bag && $bag.respond_to?(:has?) &&
                        $bag.has?(SURF) && $player && $player.respond_to?(:get_pokemon_with_move)
    holder = $player.get_pokemon_with_move(:SURF)
    !!(holder && BlueJohtoEcruteak.surf_allowed?(true))
  end
end
