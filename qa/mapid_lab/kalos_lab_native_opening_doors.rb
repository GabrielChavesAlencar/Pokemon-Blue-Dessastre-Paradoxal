# Real engine movement and transfers in a disposable Windows game.
module BlueMapIDComposedQA
  DIRECTIONS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.require!(value, message)
    raise message unless value
  end

  def self.path_to(target)
    start = [$game_player.x, $game_player.y]
    blocked = $game_map.events.values.map { |event| [event.x, event.y] } - [target]
    queue = [start]
    path = { start => [] }
    until queue.empty?
      cell = queue.shift
      return path.fetch(cell) if cell == target
      DIRECTIONS.each do |direction, (dx, dy)|
        next_cell = [cell[0] + dx, cell[1] + dy]
        next if path.key?(next_cell) || blocked.include?(next_cell)
        next unless $game_map.valid?(*next_cell) && $game_player.passable?(*cell, direction)
        path[next_cell] = path.fetch(cell) + [direction]
        queue << next_cell
      end
    end
    raise "Sem caminho no motor para #{position.inspect} -> #{target.inspect}"
  end

  def self.step(direction)
    before = position
    dx, dy = DIRECTIONS.fetch(direction)
    $game_player.move_generic(direction, true)
    require!(position == [before[0], before[1] + dx, before[2] + dy],
             "Passo recusado pelo motor: #{before.inspect} direção #{direction}")
    deadline = System.uptime + 3
    loop do
      Graphics.update
      $game_player.update
      break unless $game_player.moving?
      require!(System.uptime < deadline, "Movimento não terminou")
    end
  end

  def self.start_door(door)
    source, event_id, threshold = door.values_at("source", "event", "threshold")
    require!($game_map.map_id == source, "Porta procurada no mapa errado")
    event = $game_map.events.fetch(event_id)
    require!(event.trigger == 1 && [event.x, event.y] == threshold, "Player Touch ausente")
    directions = path_to(threshold)
    require!(!directions.empty?, "Personagem já parado no gatilho")
    directions.each { |direction| step(direction) }
    require!(event.starting, "Andar até a porta não iniciou o evento")
    directions.length
  end

  def self.start_interpreter(event_id)
    interpreter = pbMapInterpreter
    require!(!interpreter.running?, "Interpretador ocupado antes da interação")
    interpreter.setup_starting_event
    require!(interpreter.running? && interpreter.instance_variable_get(:@event_id) == event_id,
             "Interpretador escolheu outro evento")
    interpreter
  end

  def self.cross(scene, door)
    source, event_id, destination, arrival = door.values_at("source", "event", "destination", "arrival")
    steps = start_door(door)
    interpreter = start_interpreter(event_id)
    deadline = System.uptime + 3
    until $game_temp.player_transferring
      interpreter.update
      require!(interpreter.running? && System.uptime < deadline, "Evento não solicitou transferência")
      Graphics.update
    end
    requested = [$game_temp.player_new_map_id, $game_temp.player_new_x, $game_temp.player_new_y]
    require!(requested == [destination, *arrival], "Evento solicitou destino incorreto")
    scene.transfer_player
    interpreter.update
    require!(position == requested && !$game_temp.player_transferring,
             "Transferência de cena não chegou ao destino")
    { "from" => source, "event" => event_id, "to" => requested, "steps" => steps }
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    require!(Dir.empty?(saves),"scratch profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    config=load_data("Data/blue-mapid-klr04-config.dat")
    ids=(5000..5010).to_a
    require!(config.fetch("ids")==ids && (ids-load_data("Data/MapInfos.rxdata").keys).empty?,"wrong staged IDs")
    journey=config.fetch("journey")
    edges=config.fetch("doors").to_h { |d| [d.values_at("source","destination"),d] }
    require!(edges.size==20 && journey.first==5000 && journey.last==5000,"wrong opening topology")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=config.fetch("spawn")
    Game.start_new
    require!(position==config.fetch("spawn") && !$DEBUG,"native opening start changed")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    witnessed=journey.each_cons(2).map do |from,to|
      File.binwrite(File.join(profile,"stage.txt"),"walking #{from}->#{to}")
      cross(scene,edges.fetch([from,to]))
    end
    require!(witnessed.size==20 && witnessed.map { |row| row.fetch("steps") }.all? { |n| n>0 },
             "Kalos did not walk each transfer")
    require!(journey.uniq.sort==ids && position[0]==5000,"Kalos did not return after covering all maps")
    # The bundled autosave plugin may run during this long native walk.
    # Strictly identify it; no manual or personal save is loaded or accepted.
    outputs=Dir.children(saves).sort
    require!(outputs.all? { |n| n.match?(/\AAuto [1-9]\d*\.(rxdata|sav)(\.bak|\.backup)?\z/i) &&
      File.file?(File.join(saves,n)) && !File.symlink?(File.join(saves,n)) },
      "Unexpected disposable save output #{outputs.inspect}")
    File.binwrite(File.join(profile,"autosaves.txt"),outputs.join("\n"))
    File.binwrite(File.join(profile,"terrain.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE")] + journey + witnessed.map { |r| r.fetch("steps") }).join(","))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNativeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNativeNoModal)
  PluginManager.runPlugins
  BlueMapIDComposedQA.run
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
