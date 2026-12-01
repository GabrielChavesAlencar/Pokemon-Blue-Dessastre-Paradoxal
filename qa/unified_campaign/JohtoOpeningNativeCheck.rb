# Native New Bark QA only. No test override of Game.save/load or map transfers.

module JohtoOpeningNativeCheck
  DIRS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze

  def self.require!(value, message)
    raise message unless value
  end

  def self.isolate_save_directory
    folder = File.realpath(ENV.fetch("BLUE_JOHTO_QA_PROFILE"))
    save = File.realpath(File.join(folder, "saves"))
    require!(File.dirname(save).downcase == folder.downcase && File.basename(save) == "saves",
             "Johto QA: diretório de save escapou do sandbox")
    require!(SaveData.const_defined?(:SAVE_DIR, false) && SaveData.respond_to?(:get_full_path),
             "Johto QA: plugin nativo Auto Multi Save não encontrado")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, save.freeze)
    @qa_saves = save
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.path_to(destination)
    start = position[1, 2]
    forbidden = $game_map.events.values.map { |event| [event.x, event.y] } - [destination]
    queue = [start]
    paths = { start => [] }
    until queue.empty?
      here = queue.shift
      return paths.fetch(here) if here == destination
      DIRS.each do |direction, (dx, dy)|
        point = [here[0] + dx, here[1] + dy]
        next if paths.key?(point) || forbidden.include?(point)
        next unless $game_map.valid?(*point) && $game_player.passable?(*here, direction)
        paths[point] = paths.fetch(here) + [direction]
        queue << point
      end
    end
    raise "Johto QA: porta sem percurso no motor: #{position.inspect}"
  end

  def self.step(direction)
    before = position
    dx, dy = DIRS.fetch(direction)
    $game_player.move_generic(direction, true)
    require!(position == [before[0], before[1] + dx, before[2] + dy],
             "Johto QA: passo bloqueado na engine: #{before.inspect}")
    deadline = System.uptime + 4
    loop do
      Graphics.update
      $game_player.update
      break unless $game_player.moving?
      require!(System.uptime < deadline, "Johto QA: animação do passo não terminou")
    end
  end

  def self.cross(scene, row)
    source, event_id, threshold, target, arrival =
      row.values_at("source", "event", "threshold", "destination", "arrival")
    require!(position[0] == source, "Johto QA: seção da jornada incorreta")
    ev = $game_map.events.fetch(event_id)
    require!(ev.trigger == 1 && [ev.x, ev.y] == threshold, "Johto QA: Player Touch errado")
    moves = path_to(threshold)
    require!(!moves.empty?, "Johto QA: chegada encima de outro gatilho")
    moves.each { |dir| step(dir) }
    require!(ev.starting, "Johto QA: andar não acionou a porta")
    interpreter = pbMapInterpreter
    require!(!interpreter.running?, "Johto QA: interpretador já ocupado")
    interpreter.setup_starting_event
    require!(interpreter.running? && interpreter.instance_variable_get(:@event_id) == event_id,
             "Johto QA: interpretador acionou o evento errado")
    deadline = System.uptime + 4
    until $game_temp.player_transferring
      interpreter.update
      require!(interpreter.running? && System.uptime < deadline, "Johto QA: sem transferência")
      Graphics.update
    end
    requested = [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    require!(requested == [target,*arrival], "Johto QA: destino divergente")
    scene.transfer_player
    interpreter.update
    require!(position == requested && !$game_temp.player_transferring,
             "Johto QA: transferência real não concluiu")
    { "source" => source, "event" => event_id, "arrived" => requested, "steps" => moves.length }
  end

  def self.save_and_reload
    expected = position
    slot = "Blue Johto Opening Synthetic QA"
    path = File.expand_path(SaveData.get_full_path(slot))
    require!(File.dirname(path).downcase == @qa_saves.downcase && !File.exist?(path),
             "Johto QA: arquivo de save preexistente ou fora da pasta temporária")
    require!(Game.save(slot) && File.file?(path) && File.size(path) > 0,
             "Johto QA: Game.save não gravou o estado")
    saved = SaveData.read_from_file(path)
    require!(saved.is_a?(Hash), "Johto QA: estado salvo não é um save real")
    SaveData.mark_values_as_unloaded
    Game.load(saved)
    require!(position == expected, "Johto QA: Game.load não voltou à posição salva")
    expected
  end

  # mkxp-z's embedded Ruby in the pinned Game.exe lacks the json gem.
  # Only scoped, canonical ASCII and builtin Ruby are used on this side.
  def self.integers(raw, count)
    require!(raw && raw.match?(/\A(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*\z/),
             "Johto QA: linha numérica inválida")
    numbers = raw.split(",").map { |n| Integer(n, 10) }
    require!(numbers.length == count, "Johto QA: número inválido de campos")
    numbers
  end

  def self.read_config(path)
    raw = File.binread(path, 2048)
    lines = raw.split("\n", -1)
    require!(lines.length == 10 && lines.pop == "" && lines.shift == "JOHTO_SMOKE_CONFIG_V1",
             "Johto QA: formato de entrada errado")
    token = lines.shift
    require!(token.match?(/\A[a-f0-9]{24}\z/), "Johto QA: token inválido")
    spawn = integers(lines.shift, 3)
    doors = lines.map do |line|
      map, event, x, y, target, nx, ny = integers(line, 7)
      { "source" => map, "event" => event, "threshold" => [x, y],
        "destination" => target, "arrival" => [nx, ny] }
    end
    { "token" => token, "spawn" => spawn, "doors" => doors }
  end

  def self.write_proof(path, token, start, saved, doors)
    rows = ["JOHTO_SMOKE_RESULT_V1", token, start.join(","), saved.join(",")]
    rows.concat(doors.map do |door|
      [door.fetch("source"), door.fetch("event"), *door.fetch("arrived"), door.fetch("steps")].join(",")
    end)
    File.binwrite(path, rows.join("\n") + "\n")
  end

  def self.run(config_file, proof_file)
    config = read_config(config_file)
    start = config.fetch("spawn")
    require!([$data_system.start_map_id, $data_system.start_x, $data_system.start_y] == start,
             "Johto QA: System.rxdata não aponta para o quarto")
    # This harness tests the QA System start; it never enables the public Johto menu.
    if defined?(BlueRegionStart)
      require!(BlueRegionStart.request_initial("DECADES"), "Johto QA: início isolado indisponível")
    end
    Game.start_new
    require!(position == start, "Johto QA: Novo Jogo não iniciou no quarto")
    scene = Scene_Map.new
    $scene = scene
    scene.createSpritesets
    Graphics.transition(0)
    doors = []
    saved = nil
    config.fetch("doors").each_with_index do |row, i|
      doors << cross(scene,row)
      next unless i == 2
      scene.dispose
      scene = nil
      saved = save_and_reload
      scene = Scene_Map.new
      $scene = scene
      scene.createSpritesets
    end
    require!(position[0] == start[0] && doors.length == 6 && !saved.nil?,
             "Johto QA: volta ao quarto incompleta")
    write_proof(proof_file, config.fetch("token"), start, saved, doors)
  ensure
    scene.dispose if scene
  end
end
