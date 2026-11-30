# Outfit changes only the renderer's reader on these three scoped maps.
# It never mutates PlayerMetadata, avatar ID, equipment, inventory or saves
# outside the versioned Johto story receipt.
module BlueJohtoRadioDisguise
  CITY = 604
  KEY = "goldenrod_radio_disguise_v1".freeze
  GRUNT = :BLUE_JOHTO_RADIO_UNMASK_GRUNT
  PREFIX = "JH_J15_RADIO_DISGUISE_".freeze
  GUARD_NAME = "JH_J15_RADIO_OCCUPATION_UPPER_GUARD".freeze

  module NativeOutfit
    def character_name
      if equal?($game_player)
        outfit = BlueJohtoRadioDisguise.native_outfit
        return outfit if outfit
      end
      super
    end
  end

  def self.point?(point)
    point.is_a?(Array) && point.size == 2 && point.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(lobby, locker, landing, city_door, uniform, clerk, silver, guard)
    return false unless [lobby, locker].all? { |map| map.is_a?(Integer) && (1..999).cover?(map) &&
                                              !(600..699).cover?(map) } && lobby != locker
    return false unless point?(landing) && point?(city_door) &&
                        [clerk, silver, guard].all? { |id| id.is_a?(Integer) && id.positive? } && silver != guard
    return false unless uniform.is_a?(String) && uniform.match?(/\A[A-Za-z0-9_ .()-]{1,90}\z/) &&
                        defined?(pbResolveBitmap) && pbResolveBitmap("Graphics/Characters/#{uniform}")
    return false unless defined?(BlueJohtoRadioOccupation) && defined?(EventHandlers) &&
                        EventHandlers.respond_to?(:add) && defined?(Game_Player) &&
                        Game_Player.method_defined?(:character_name) && defined?(pbRgssExists?) &&
                        [CITY, lobby, locker].all? { |map| pbRgssExists?(format("Data/Map%03d.rxdata", map)) }
    proposal = [lobby, locker, landing.dup.freeze, city_door.dup.freeze, uniform.dup.freeze, clerk, silver, guard].freeze
    return @binding == proposal if @binding
    Game_Player.prepend(NativeOutfit)
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_radio_disguise_visual,
                      proc { |_scene, _changed| sync })
    true
  end

  def self.active?
    !!(@binding && defined?(BlueJohtoRadioOccupation) &&
       BlueJohtoRadioOccupation.active? && BlueJohtoRadioOccupation.native_lobby_entered?)
  end

  def self.progress(create = false)
    return nil unless active?
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    return create ? (flags[KEY] = {}) : {} unless flags.key?(KEY)
    entry = flags[KEY]
    return nil unless entry.is_a?(Hash) && entry.all? { |key, value| %w[outfit exposed grunt].include?(key) && value == true }
    return nil if (entry["exposed"] && !entry["outfit"]) || (entry["grunt"] && !entry["exposed"])
    entry
  end

  def self.scope?(room)
    @binding && $game_map && $game_map.map_id == room && active?
  end

  def self.native_outfit
    return nil unless @binding && $game_map && [CITY, @binding[0], @binding[1]].include?($game_map.map_id)
    entry = progress
    return nil unless entry && entry["outfit"] && !entry["exposed"] &&
                      $PokemonGlobal && !$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle
    @binding[4]
  end

  def self.access_earned?
    entry = progress
    !!(entry && entry["exposed"] && entry["grunt"])
  end

  def self.actor(id, name)
    return nil unless $game_map
    event = $game_map.events[id]
    event if event && event.respond_to?(:name) && event.name == name
  end

  def self.facing?(event)
    return false unless event && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [event.x, event.y]
  end

  def self.render_event(id, name, switch, wanted)
    event = actor(id, name)
    return false unless event && $game_self_switches
    key = [$game_map.map_id, id, switch]
    return true if !!$game_self_switches[key] == wanted
    $game_self_switches[key] = wanted
    event.refresh if event.respond_to?(:refresh)
    true
  end

  def self.sync
    return false unless @binding && $game_map && $game_map.map_id == @binding[0] &&
                        defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    entry = progress
    revealed = !!(entry && entry["exposed"] && !entry["grunt"])
    cleared = !!(entry && entry["grunt"])
    render_event(@binding[6], PREFIX + "SILVER", "A", revealed)
    render_event(@binding[7], GUARD_NAME, "B", cleared)
    true
  end

  def self.enter(city, locker, x, y)
    return false unless city == CITY && scope?(CITY) && locker == @binding[1] && [x, y] == @binding[2] &&
                        $game_player && [$game_player.x, $game_player.y] == @binding[3] &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([locker, x, y, 8]) }
    !!($game_map && $game_map.map_id == locker)
  end

  def self.outfit(room)
    return false unless @binding && room == @binding[1] && scope?(room) && facing?(actor(@binding[5], PREFIX + "LOCKER"))
    entry = progress
    return false unless entry
    if entry["exposed"]
      pbMessage(_INTL("O disfarce já foi descoberto. A passagem de volta continua livre."))
      return false
    end
    if entry["outfit"]
      pbMessage(_INTL("Seu uniforme já está pronto. Volte à entrada da Rádio a pé."))
      return true
    end
    return false unless pbConfirmMessage(_INTL("Vestir o uniforme Rocket para investigar a Rádio?"))
    return false unless scope?(room) && facing?(actor(@binding[5], PREFIX + "LOCKER"))
    entry = progress(true)
    return false unless entry && !entry["outfit"] && !entry["exposed"]
    entry["outfit"] = true
    pbMessage(_INTL("Você vestiu o uniforme Rocket. Volte à Torre de Rádio pela rua."))
    true
  end

  def self.silver(room)
    return false unless @binding && room == @binding[0] && scope?(room) &&
                        facing?(actor(@binding[6], PREFIX + "SILVER"))
    entry = progress
    return false unless entry && entry["exposed"] && !entry["grunt"]
    pbMessage(_INTL("Silver: Já descobriram que você não é Rocket. Enfrente o vigia ou volte para se preparar."))
    true
  end

  def self.guard(room, id)
    return false unless @binding && room == @binding[0] && id == @binding[7] && scope?(room) &&
                        facing?(actor(id, GUARD_NAME))
    entry = progress
    return false unless entry && !entry["grunt"]
    unless entry["exposed"]
      unless native_outfit
        pbMessage(_INTL("Rocket: Só entra pessoal autorizado. Não bloqueie a passagem para a rua."))
        return false
      end
      return false unless actor(@binding[6], PREFIX + "SILVER") && $game_self_switches
      entry["exposed"] = true
      sync
      pbMessage(_INTL("Silver: Eu reconheceria você mesmo vestido de Rocket. Esse uniforme não vai enganar mais ninguém."))
      pbMessage(_INTL("Vigia Rocket: Um impostor? Prepare-se para responder por isso."))
      return true
    end
    mode = defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(GRUNT, "Vigia da Radio", mode) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
                        $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Enfrentar o vigia Rocket?"))
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless scope?(room) && progress.equal?(entry) &&
                        facing?(actor(id, GUARD_NAME)) && TrainerBattle.start(GRUNT, "Vigia da Radio", mode) == true
    return false unless scope?(room) && progress.equal?(entry)
    entry["grunt"] = true
    sync
    pbMessage(_INTL("O vigia saiu do caminho. A saída para Goldenrod continua livre."))
    true
  end
end
