# frozen_string_literal: true
# Opt-in physical QA callbacks. The mountkit supplies exact, reviewed event
# coordinates. This file does not allocate Maps or unlock any of the three arcs.
module PaldeaAreaZeroPhysical
  G = PaldeaAreaZeroStoryGate
  A = G::A
  GATES = { entry: 8050, descent: 8050, gate_exit: 8050, lab_in: 8051, gate_out: 8051, lab_out: 8056 }.freeze
  STATION_MAPS = (8052..8055).freeze
  KINDS = %i[portal station_in station_out station_terminal].freeze

  def self.bind!(rows)
    raise ArgumentError, "Area Zero binding already mounted" if @bindings
    slots = {}
    rows.each do |r|
      key, map, id, name, x, y, kind, number = r
      raise ArgumentError, "Invalid Area Zero event identity" unless key.is_a?(Symbol) && !slots.key?(key) &&
        [id, x, y].all? { |n| n.is_a?(Integer) && n >= 0 } && id > 0 &&
        name.is_a?(String) && name.start_with?("Paldea: Area Zero ") && KINDS.include?(kind)
      valid = case kind
              when :portal
                GATES[key] == map && number.nil?
              when :station_in
                map == 8051 && number.is_a?(Integer) && number.between?(1,4)
              when :station_out, :station_terminal
                number.is_a?(Integer) && number.between?(1,4) && map == STATION_MAPS.begin + number - 1
              end
      raise ArgumentError, "Unexpected Area Zero map owner" unless valid
      raise ArgumentError, "Duplicate Area Zero event" if slots.values.any? { |o| o[0,2] == [map,id] || o[0] == map && o[3,2] == [x,y] }
      slots[key] = [map, id, name.dup.freeze, x, y, kind, number].freeze
    end
    KINDS.drop(1).each do |kind|
      ns = slots.values.select { |slot| slot[5] == kind }.map(&:last).sort
      raise ArgumentError, "Missing or duplicated research station" unless ns == [1,2,3,4]
    end
    raise ArgumentError, "Missing Area Zero gate" unless (GATES.keys - slots.keys).empty?
    @bindings = slots.freeze
  end

  def self.owned(key, id, event, map, player)
    return nil unless @bindings && map && event && player
    row = @bindings[key]
    return nil unless row
    map_id, native_id, name, x, y, = row
    return nil unless map.map_id == map_id && native_id == id &&
      map.events[id].equal?(event) && event.name == name && event.x == x && event.y == y
    return nil unless (player.x - x).abs + (player.y - y).abs <= 1
    row
  end

  def self.allowed?(key, row, global)
    return false unless row && global
    case row[5]
    when :station_in
      return G.station_allowed?(global, row[6])
    when :station_out
      return true  # An incomplete cleared flag must never strand the player.
    when :portal
      return true if [:gate_exit, :gate_out, :lab_out].include?(key)
      return G.lab_allowed?(global) if key == :lab_in
      return G.available?(global)
    end
    false
  end

  def self.portal?(key, id, event)
    row = owned(key, id, event, $game_map, $game_player)
    return false unless row
    return true if allowed?(key, row, $PokemonGlobal)
    case key
    when :entry, :descent
      pbMessage("Conclua os três caminhos da Caça ao Tesouro antes de descer.")
    when :lab_in
      pbMessage("O laboratório continua selado. Consulte os painéis das quatro estações.")
    else
      pbMessage("A estação anterior precisa estar registrada no seu comunicador.")
    end
    false
  end

  def self.record_station(key, id, event, map, player, global)
    row = owned(key, id, event, map, player)
    return :wrong_panel unless row && row[5] == :station_terminal
    station = row[6]
    return :locked unless global && G.station_allowed?(global, station)
    state = A.current_state(global)
    flag = G::STATIONS.fetch(station - 1)
    return :already_recorded if state[flag] == true
    global.instance_variable_set(A::STORE, state.merge(flag => true).freeze)
    :recorded
  end

  def self.panel(key, id, event)
    status = record_station(key, id, event, $game_map, $game_player, $PokemonGlobal)
    case status
    when :recorded
      pbMessage("O painel aceita a senha. A trava desta estação foi desativada.")
    when :already_recorded
      pbMessage("Este painel já está registrado.")
    when :locked
      pbMessage("O painel ainda está bloqueado.")
    end
    status
  end
end
