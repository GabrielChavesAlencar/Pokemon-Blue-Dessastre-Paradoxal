# J19.1. Four physically displayed native event tiles, with rotation and swaps.
# No Unown table, Report, Escape Rope door, other puzzle or preview flag.
module BlueJohtoAlphKabuto
  KEY = "ruins_alph_kabuto_authored_v1".freeze
  PREFIX = "JH_J19_ALPH_KABUTO_".freeze
  PTS = [[5, 4].freeze, [9, 4].freeze, [5, 8].freeze, [9, 8].freeze].freeze
  CONSOLE = [11, 10].freeze
  INITIAL = [[2, 1].freeze, [0, 3].freeze, [3, 2].freeze, [1, 1].freeze].freeze
  TARGET = [[0, 0].freeze, [1, 0].freeze, [2, 0].freeze, [3, 0].freeze].freeze
  ROTATIONS = [2, 4, 8, 6].freeze

  def self.point?(p)
    p.is_a?(Array) && p.size == 2 && p.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.id?(n)
    n.is_a?(Integer) && n.positive?
  end

  def self.mid?(n)
    n.is_a?(Integer) && (1..999).cover?(n) && !(600..699).cover?(n)
  end

  def self.register(gates, pads, console, sprites)
    return false unless gates.is_a?(Array) && gates.size == 2 && gates.all? { |row|
      row.is_a?(Array) && row.size == 4 && id?(row[0]) && id?(row[1]) && point?(row[2]) &&
        row[3].is_a?(Array) && row[3].size == 4 && mid?(row[3][0]) &&
        point?(row[3][1, 2]) && row[3][3] == 8
    }
    comes_from = [gates[0][0], *gates.map { |row| row[3][0] }]
    return false unless comes_from.uniq.size == 3 && gates[0][0] == 629 && gates[1][0] == comes_from[1] &&
                        gates[0][3][1, 2] == [7, 10] && gates[1][2] == [7, 2] && gates[1][3][1, 2] == [7, 12]
    return false unless pads.is_a?(Array) && pads.size == 4 && ([console] + pads).uniq.size == 5 &&
                        ([console] + pads).all? { |n| id?(n) } &&
                        sprites.is_a?(Array) && sprites.size == 4 && sprites.uniq.size == 4 &&
                        defined?(pbResolveBitmap) && sprites.all? { |s|
      s.is_a?(String) && s.match?(/\A[A-Za-z0-9_ .()-]{1,90}\z/) && pbResolveBitmap("Graphics/Characters/#{s}")
    }
    return false unless defined?(BlueJohtoPilot) && defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbRgssExists?) && comes_from.all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) }
    rows = gates.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    prop = [rows, pads.dup.freeze, console, sprites.map { |s| s.dup.freeze }.freeze].freeze
    return @binding == prop if @binding
    @binding = prop
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_alph_kabuto_tiles,
                      proc { |_scene, _changed| refresh_board })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoPilot) && defined?(BlueRegions)
    record = BlueJohtoPilot.regional_state
    return nil unless record && record["johto_pilot"].is_a?(Hash) &&
                      BlueRegions.local_achievements(record, "JOHTO").include?("ZEPHYR")
    record["johto_pilot"]
  end

  def self.board?(board)
    board.is_a?(Array) && board.size == 4 && board.all? { |cell|
      cell.is_a?(Array) && cell.size == 2 && cell.all? { |n| n.is_a?(Integer) && (0..3).cover?(n) }
    } && board.map(&:first).sort == [0, 1, 2, 3]
  end

  def self.receipt(local)
    return nil unless local
    return {} unless local.key?(KEY)
    state = local[KEY]
    return nil unless state.is_a?(Hash) && (state.keys - %w[foyer chamber board solved]).empty? &&
                      state["foyer"] == true
    if state.key?("chamber")
      return nil unless state["chamber"] == true && board?(state["board"])
    else
      return nil if state.key?("board") || state.key?("solved")
    end
    return nil if state.key?("solved") && (state["solved"] != true || state["board"] != TARGET)
    state
  end

  def self.kabuto_solved?
    state = receipt(flags)
    !!(state && state["solved"])
  end

  def self.native_actor(mid, id, name, at)
    return nil unless $game_map && $game_map.map_id == mid
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + name && [ev.x, ev.y] == at
  end

  def self.in_chamber?
    !!(@binding && $game_map && $game_map.map_id == @binding[0][1][3][0])
  end

  def self.pad(i)
    return nil unless in_chamber?
    native_actor($game_map.map_id, @binding[1][i], "PAD#{i}", PTS[i])
  end

  def self.facing?(ev)
    return false unless ev && $game_player
    dir = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    dir && [$game_player.x + dir[0], $game_player.y + dir[1]] == [ev.x, ev.y]
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.touch?(i)
    mid, id, at, _ = @binding[0][i]
    native_actor(mid, id, "GO#{i}", at) && $game_player && [$game_player.x, $game_player.y] == at
  end

  def self.enter(i)
    return false unless @binding && i.is_a?(Integer) && [0, 1].include?(i) && !@busy && !debug? && touch?(i) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen? && (i == 0 || data["foyer"])
    goal = @binding[0][i][3]
    allowed = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless flags.equal?(local) && touch?(i) && !debug?
        BlueRegionTravel.move_to(goal)
        next unless flags.equal?(local) && !local.frozen? && $game_map && $game_player &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
        now = receipt(local)
        next unless now
        if i == 0
          local[KEY] = { "foyer" => true } unless now["foyer"]
        elsif now["foyer"] && !now["chamber"]
          local[KEY] = now.merge("chamber" => true, "board" => INITIAL.map(&:dup))
        end
        refresh_board if i == 1
        allowed = true
      end
    ensure
      @busy = false
    end
    allowed
  end

  def self.display(board)
    return false unless board?(board) && in_chamber?
    objects = (0..3).map { |i| pad(i) }
    return false unless objects.all? { |ev|
      ev && ev.respond_to?(:character_name=) && ev.respond_to?(:direction=) && ev.respond_to?(:pattern=)
    }
    board.each_with_index do |(piece, turn), i|
      objects[i].character_name = @binding[3][piece]
      objects[i].direction = ROTATIONS[turn]
      objects[i].pattern = 0
    end
    return false unless objects.each_with_index.all? { |ev, i|
      piece, turn = board[i]
      ev.character_name == @binding[3][piece] && ev.direction == ROTATIONS[turn] && ev.pattern == 0
    }
    true
  end

  def self.refresh_board
    return false unless in_chamber?
    data = receipt(flags)
    !!(data && data["chamber"] && display(data["board"]))
  end

  def self.commit_board(local, previous, board)
    return false unless in_chamber? && flags.equal?(local) && receipt(local).equal?(previous) &&
                        !local.frozen? && !previous["solved"] && board?(board) && !debug?
    committed = false
    begin
      return false unless display(board)
      record = previous.merge("board" => board.map(&:dup))
      record["solved"] = true if board == TARGET
      local[KEY] = record
      committed = true
    ensure
      display(previous["board"]) unless committed
    end
    pbMessage(_INTL("Os quatro fragmentos formam Kabuto. O mosaico foi resolvido.")) if board == TARGET
    true
  end

  def self.tile(i)
    return false unless i.is_a?(Integer) && (0..3).cover?(i) && !@busy && !debug?
    local = flags
    data = receipt(local)
    ev = pad(i)
    return false unless data && data["chamber"] && facing?(ev)
    if data["solved"]
      pbMessage(_INTL("O mosaico de Kabuto já está montado."))
      return true
    end
    @busy = true
    begin
      options = [_INTL("Girar 90°"), _INTL("Trocar de lugar"), _INTL("Voltar")]
      answer = pbMessage(_INTL("Mosaico de Kabuto: o que fazer com este fragmento?"), options, options.size)
      return false unless facing?(ev) && pad(i).equal?(ev) && receipt(local).equal?(data)
      board = data["board"].map(&:dup)
      case answer
      when 0
        board[i][1] = (board[i][1] + 1) % ROTATIONS.size
      when 1
        labels = [_INTL("Noroeste"), _INTL("Nordeste"), _INTL("Sudoeste"), _INTL("Sudeste"), _INTL("Voltar")]
        other = pbMessage(_INTL("Trocar com qual lado do mosaico?"), labels, labels.size)
        return false unless other.is_a?(Integer) && (0..3).cover?(other) && other != i &&
                            facing?(ev) && pad(i).equal?(ev)
        board[i], board[other] = board[other], board[i]
      else
        return false
      end
      commit_board(local, data, board)
    ensure
      @busy = false
    end
  end

  def self.console
    return false unless in_chamber? && !@busy && !debug?
    local = flags
    data = receipt(local)
    ev = native_actor($game_map.map_id, @binding[2], "CONSOLE", CONSOLE)
    return false unless data && data["chamber"] && facing?(ev)
    if data["solved"]
      pbMessage(_INTL("Inscrição: A imagem de Kabuto foi recomposta. A saída ao sul está livre."))
      return true
    end
    @busy = true
    begin
      pbMessage(_INTL("Inscrição: Una os quatro fragmentos da imagem de Kabuto; cada lado pode girar."))
      return false unless pbConfirmMessage(_INTL("Restaurar os quatro fragmentos à posição inicial?"))
      return false unless in_chamber? && native_actor($game_map.map_id, @binding[2], "CONSOLE", CONSOLE).equal?(ev) &&
                          facing?(ev)
      commit_board(local, data, INITIAL)
    ensure
      @busy = false
    end
  end
end
