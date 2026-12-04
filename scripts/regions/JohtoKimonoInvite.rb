# J17.1 only. No Pokémon, battle, item, selection, transport or unlock.
module BlueJohtoKimonoInvite
  KEY = "ecruteak_kimono_invitation_v1".freeze
  HOST = "JH_J17_KIMONO_INVITE_HOST".freeze

  def self.point?(value, size)
    value.is_a?(Array) && value.size == size && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(city, theater, door, landing, host, host_at)
    return false unless city == 605 && theater.is_a?(Integer) && (1..999).cover?(theater) &&
                        !(600..699).cover?(theater)
    return false unless point?(door, 2) && point?(landing, 3) && landing[2] == 8 &&
                        point?(host_at, 2) && landing[0, 2] != host_at && host.is_a?(Integer) && host.positive?
    return false unless defined?(BlueJohtoRadioFinale) && defined?(BlueJohtoDragonsDen) &&
                        defined?(BlueJohtoDanceTheater) && defined?(EventHandlers) &&
                        EventHandlers.respond_to?(:add) && defined?(pbRgssExists?) &&
                        [city, theater].all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) }
    proposal = [city, theater, door.dup.freeze, landing.dup.freeze, host, host_at.dup.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_enter_map, :blue_johto_kimono_entry,
                      proc { |old_map| note_entry(old_map) })
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_kimono_stage,
                      proc { |scene, changed| stage(scene, changed) })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    data = BlueJohtoPilot.progress
    data if data.is_a?(Hash)
  end

  def self.eligible?
    local = flags
    !!(local && BlueJohtoRadioFinale.restored? && BlueJohtoDragonsDen.earned_rising? &&
       BlueJohtoDanceTheater.story && local["dance_theater_rocket_defeated"] == true)
  end

  def self.receipt(local)
    return nil unless local
    return {} unless local.key?(KEY)
    row = local[KEY]
    return nil unless row.is_a?(Hash) && row["arrived"] == true &&
                      row.all? { |k, v| ["arrived", "invited"].include?(k) && v == true }
    row
  end

  def self.invited?
    return false unless eligible?
    record = receipt(flags)
    !!(record && record["invited"])
  end

  def self.theater_map?(id)
    !!(@binding && @binding[1] == id)
  end

  def self.note_entry(old_map)
    @entry = nil
    return false unless eligible? && old_map == @binding[0] && $game_map && theater_map?($game_map.map_id) &&
                        $game_temp && $game_player && [$game_player.x, $game_player.y] == @binding[2]
    request = [$game_temp.player_new_map_id, $game_temp.player_new_x,
               $game_temp.player_new_y, $game_temp.player_new_direction]
    expected = [@binding[1], *@binding[3]]
    local = flags
    actor = host
    return false unless request.all? { |part| part.is_a?(Integer) } && request == expected && local && actor
    @entry = [request.freeze, local, $game_player, actor].freeze
    true
  end

  def self.host
    return nil unless @binding && $game_map && theater_map?($game_map.map_id)
    actor = $game_map.events[@binding[4]]
    actor if actor && actor.respond_to?(:name) && actor.name == HOST && [actor.x, actor.y] == @binding[5]
  end

  def self.stage(scene, changed)
    claim, @entry = @entry, nil
    actor = host
    return false unless actor && $game_self_switches
    local = flags
    data = receipt(local)
    show = !!(eligible? && data)
    if claim && changed == true && show && defined?(Scene_Map) && scene.is_a?(Scene_Map) &&
       $game_player.equal?(claim[2]) && actor.equal?(claim[3]) && local.equal?(claim[1])
      position = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
      if position.all? { |part| part.is_a?(Integer) } && position == claim[0]
        local[KEY] = { "arrived" => true } unless data["arrived"] || local.frozen?
      end
    end
    key = [$game_map.map_id, @binding[4], "A"]
    if !!$game_self_switches[key] != show
      $game_self_switches[key] = show
      actor.refresh if actor.respond_to?(:refresh)
    end
    true
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    step = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    step && [$game_player.x + step[0], $game_player.y + step[1]] == [actor.x, actor.y]
  end

  def self.talk
    actor = host
    return false unless eligible? && facing?(actor) && !@speaking && $game_self_switches &&
                        $game_self_switches[[$game_map.map_id, @binding[4], "A"]] == true
    local = flags
    row = receipt(local)
    return false unless row && !local.frozen?
    unless row["arrived"]
      pbMessage(_INTL("Anfitriã: Nosso convite é recebido após entrar pela porta do teatro, vindo de Ecruteak."))
      return false
    end
    if row["invited"]
      pbMessage(_INTL("Anfitriã: Seu nome já está na lista das Kimono Girls. Nosso próximo encontro será aqui."))
      return true
    end
    visitor = $game_player
    @speaking = true
    begin
      return false unless pbConfirmMessage(_INTL("Anfitriã: As cinco Kimono Girls gostariam de encontrar você neste palco. Aceita o convite?"))
      return false unless eligible? && flags.equal?(local) && receipt(local).equal?(row) &&
                          $game_player.equal?(visitor) && host.equal?(actor) && facing?(actor) && !local.frozen?
      local[KEY] = row.merge("invited" => true)
      pbMessage(_INTL("Anfitriã: Convite anotado. Obrigada por vir pessoalmente ao teatro."))
      true
    ensure
      @speaking = false
    end
  end
end
