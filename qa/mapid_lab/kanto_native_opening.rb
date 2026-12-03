# Read-only checkpoints and footpaths from the current native map.
require "json"
module BlueMapIDKantoOpeningQA
  ROOT = BlueMapIDKantoStartQA::ROOT
  NONCE = BlueMapIDKantoStartQA::NONCE
  STEPS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze

  def self.observe(event)
    receiver = event.self
    method = event.method_id
    call = event.event == :call
    if receiver.is_a?(CharacterSelectionScene) && method == :pbMidScene && call
      mark("character", "native")
    elsif receiver.is_a?(PokemonEntryScene2) && method == :pbEntry && call
      mark("name_cursor", receiver.instance_variable_get(:@cursorpos))
    elsif defined?(PokemonEntryScene) && receiver.is_a?(PokemonEntryScene) && method == :pbEntry && call
      mark("name_keyboard", "native")
    elsif receiver.equal?(BlueKantoPilot)
      if method == :choose_profile && call
        mark("profile", position.join(","))
      elsif method == :meet_mom && call
        mark("mom", position.join(","))
      elsif method == :choose_starter && call
        mark("oak", position.join(","))
      elsif method == :choose_starter_ball && call
        mark("starter_ball", event.binding.local_variable_get(:species))
      elsif method == :choose_starter_ball && !call && BlueKantoPilot.starter
        pkmn = $player.party.first
        if $player.party.length == 1 && pkmn.species == :SQUIRTLE && pkmn.level == 5 &&
           !pkmn.fainted? && $player.badge_count.zero? && BlueKantoPilot.starter == :SQUIRTLE
          mark("starter", "species=SQUIRTLE level=5 party=1 badges=0")
        end
      end
    end
    update if !call && method == :update && receiver.equal?($scene) && receiver.is_a?(Scene_Map)
  rescue StandardError => error
    File.binwrite(File.join(ROOT, "error.txt"), error.full_message)
    exit! 1
  end

  def self.mark(name, value)
    return if (@seen ||= {})[name]
    BlueMapIDKantoStartQA.record(name + ".txt", value)
    @seen[name] = true
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.update
    return if $game_player.moving?
    point = position
    mark("downstairs", point.join(",")) if point == [278, 9, 2]
    mark("pallet", point.join(",")) if point == [276, 18, 8]
    mark("oak_lab", point.join(",")) if point == [277, 6, 12]
    @serial ||= 1
    path = File.join(ROOT, "request-#{@serial}.json")
    return unless File.file?(path)
    request = JSON.parse(File.binread(path))
    raise "invalid QA route request" unless request["nonce"] == NONCE
    result = { "position" => point, "direction" => $game_player.direction,
               "map_event" => nil, "path" => nil }
    if request["map"] == point.first && request["event"]
      target = $game_map.events.fetch(request["event"])
      result["map_event"] = [target.id, target.name, target.x, target.y, target.trigger]
      result["path"] = route(target, request.fetch("action"))
    end
    tmp = File.join(ROOT, "response-#{@serial}.tmp")
    File.binwrite(tmp, JSON.generate(result.merge("nonce" => NONCE)))
    File.rename(tmp, File.join(ROOT, "response-#{@serial}.json"))
    @serial += 1
  end

  def self.route(target, action)
    from = [$game_player.x, $game_player.y]
    tile = [target.x, target.y]
    # Exclude unrelated touch events. The final step to the chosen door is
    # issued as real input even when the door itself blocks physical movement.
    touch = $game_map.events.values.select { |event| [1, 2].include?(event.trigger) }
    forbidden = touch.to_h { |event| [[event.x, event.y], true] }
    forbidden[tile] = true
    queue = [[from, []]]
    seen = { from => true }
    until queue.empty?
      cell, path = queue.shift
      STEPS.each do |direction, (dx, dy)|
        next_cell = [cell[0] + dx, cell[1] + dy]
        if next_cell == tile
          # Action NPCs are approached from below so facing them never
          # requires a passable side step onto an occupied event tile.
          final = $game_player.passable?(cell[0], cell[1], direction)
          return [path, direction] if action == "touch" || !final
        end
        next if forbidden[next_cell] || seen[next_cell] || !$game_map.valid?(*next_cell)
        next unless $game_player.passable?(cell[0], cell[1], direction)
        seen[next_cell] = true
        queue << [next_cell, path + [direction]]
      end
    end
    nil
  end

  TRACE = TracePoint.new(:call, :return) { |event| observe(event) }
end
