# Native New Bark, Routes 29–31, Violet, Sprout 1F and authored gym QA.

module JohtoOpeningNativeCheck
  DIRS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze
  SYNTHETIC_SLOT = "Blue Johto Opening Synthetic QA".freeze
  AUTO_SLOTS = ["Auto 1", "Auto 2", "Auto 3"].freeze
  AUTO_EVERY = 300

  def self.require!(value, message)
    raise message unless value
  end

  def self.isolate_save_directory
    folder = File.realpath(ENV.fetch("BLUE_JOHTO_QA_PROFILE"))
    save = File.realpath(File.join(folder, "saves"))
    require!(File.dirname(save).downcase == folder.downcase && File.basename(save) == "saves" &&
             Dir.empty?(save),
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

  def self.dry_tile?(point)
    terrain = $game_map.terrain_tag(*point)
    !terrain.can_surf && !terrain.ledge && !terrain.ice &&
      !terrain.waterfall && !terrain.waterfall_crest
  end

  def self.on_foot!
    require!(!$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle &&
             !$game_player.through && dry_tile?(position[1, 2]),
             "Johto QA: a caminhada saiu de terra firme ou usou um modo especial")
  end

  def self.path_to(destination, dry: false)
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
        next if dry && !dry_tile?(point)
        paths[point] = paths.fetch(here) + [direction]
        queue << point
      end
    end
    raise "Johto QA: porta sem percurso no motor: #{position.inspect}"
  end

  def self.finish_foot_animation
    deadline = System.uptime + 4
    loop do
      Graphics.update
      $game_player.update
      break unless $game_player.moving?
      require!(System.uptime < deadline, "Johto QA: animação do passo não terminou")
    end
  end

  def self.step(direction)
    before = position
    dx, dy = DIRS.fetch(direction)
    target = [before[0],before[1]+dx,before[2]+dy]
    measure_foot_action(:walk,target) do
      $game_player.move_generic(direction,true)
      require!(position==target, "Johto QA: passo bloqueado na engine: #{before.inspect}")
      finish_foot_animation
    end
  end

  def self.cross(scene, row, dry: false)
    source, event_id, threshold, target, arrival =
      row.values_at("source", "event", "threshold", "destination", "arrival")
    require!(position[0] == source, "Johto QA: seção da jornada incorreta")
    ev = $game_map.events.fetch(event_id)
    require!(ev.trigger == 1 && [ev.x, ev.y] == threshold, "Johto QA: Player Touch errado")
    on_foot! if dry
    moves = path_to(threshold, dry: dry)
    require!(!moves.empty?, "Johto QA: chegada encima de outro gatilho")
    moves.each { |dir| step(dir); on_foot! if dry }
    require!(ev.starting, "Johto QA: andar não acionou a porta")
    touched = position
    require!(touched == [source,*threshold], "Johto QA: posição do gatilho divergente")
    interpreter = pbMapInterpreter
    require!(!interpreter.running?, "Johto QA: interpretador já ocupado")
    interpreter.setup_starting_event
    require!(interpreter.running? && interpreter.instance_variable_get(:@event_id) == event_id,
             "Johto QA: interpretador acionou o evento errado")
    deadline = System.uptime + 4
    scene_stage("door #{source}/#{event_id}") do
      until $game_temp.player_transferring
        interpreter.update
        require!(interpreter.running? && System.uptime < deadline, "Johto QA: sem transferência")
        Graphics.update
      end
    end
    requested = [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    require!(requested == [target,*arrival], "Johto QA: destino divergente")
    scene_stage("transfer #{source}/#{event_id}") do
      scene.transfer_player
      interpreter.update
    end
    require!(position == requested && !$game_temp.player_transferring,
             "Johto QA: transferência real não concluiu")
    on_foot! if dry
    { "source" => source, "event" => event_id, "arrived" => requested, "steps" => moves.length,
      "touched" => touched }
  end

  def self.dry_walk(destination)
    on_foot!
    require!(position[0] == destination[0], "Johto QA: trecho seco no mapa errado")
    moves = path_to(destination[1, 2], dry: true)
    require!(!moves.empty?, "Johto QA: trecho seco não andou")
    moves.each { |direction| step(direction); on_foot! }
    require!(position == destination && !pbMapInterpreter.running?, "Johto QA: marco seco inválido")
    moves.length
  end

  def self.cross_pbs(scene, from, to, direction)
    on_foot!
    dx, dy = DIRS.fetch(direction)
    x, y = from[1, 2]
    require!(position == from && from[0] != to[0] && !$game_map.valid?(x+dx, y+dy) &&
             !$game_switches[96] && !$game_temp.player_transferring && !pbMapInterpreter.running?,
             "Johto QA: borda PBS não alcançada a pé: #{from.inspect}")
    require!($game_player.passable?(x, y, direction), "Johto QA: passagem PBS bloqueada: #{from.inspect}")
    step(direction)
    # Game_Map#update inside the normal scene loop invokes the factory. No
    # map setup, event transfer, moveto or computed arrival is injected here.
    scene_stage("PBS #{from[0]}->#{to[0]}") do
      scene.updateMaps
      scene.updateSpritesets
      Graphics.update
    end
    arrived = position
    require!(arrived == to && !$game_temp.player_transferring && !pbMapInterpreter.running?,
             "Johto QA: borda PBS chegou em #{arrived.inspect}, esperava #{to.inspect}")
    on_foot!
    [*from, direction, *arrived]
  end

  def self.route30_segment(scene, city, markers, violet_config, sprout_config, gym_config, route32)
    city_edge, r30_south, r30_north, r31_south, r31_waypoint = markers
    walks, borders = [], []
    walks << dry_walk(city_edge)
    borders << cross_pbs(scene, city_edge, r30_south, 8)
    walks << dry_walk(r30_north)
    borders << cross_pbs(scene, r30_north, r31_south, 8)
    walks << dry_walk(r31_waypoint)
    reached = position
    violet = violet_segment(scene, r31_waypoint, violet_config, sprout_config, gym_config, route32)
    walks << dry_walk(r31_south)
    borders << cross_pbs(scene, r31_south, r30_north, 2)
    walks << dry_walk(r30_south)
    borders << cross_pbs(scene, r30_south, city_edge, 2)
    walks << dry_walk(city)
    {"walks" => walks, "borders" => borders, "reached" => reached, "returned" => position,
     "violet" => violet}
  end

  def self.violet_segment(scene, south, config, sprout_config, gym_config, route32)
    route_border, violet_border, tower, gates =
      config.values_at("route_border", "violet_border", "tower", "doors")
    doors, walks, borders = [], [], []
    2.times { |i| doors << cross(scene, gates.fetch(i), dry: true) }
    walks << dry_walk(route_border)
    borders << cross_pbs(scene, route_border, violet_border, 4)
    doors << cross(scene, gates.fetch(2), dry: true)
    walks << dry_walk(sprout_config.fetch("outside"))
    sprout = sprout_segment(scene, sprout_config)
    reached = sprout.fetch("doors").first.fetch("touched")
    require!(reached == tower, "Johto QA: porta real da Sprout Tower não foi usada")
    load "Data/blue-johto-falkner-proof.rb"
    gym, passage = JohtoFalknerNativeBattleCheck.with_johto_region_state do |state|
      JohtoFalknerNativeBattleCheck.phase("ROUTE32_BEFORE_BADGE")
      old = route32.fetch("bypass").map { |edge| deny_border(scene,edge) }
      before = route32_gate(scene,route32.fetch("gate"),false)
      gym_proof = gym_segment(scene,gym_config,state)
      JohtoFalknerNativeBattleCheck.phase("ROUTE32_AFTER_BADGE")
      require!(BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"],
               "Johto QA: gate não recebeu o badge real da mesma batalha")
      after = route32_gate(scene,route32.fetch("gate"),true)
      walk = dry_walk(route32.fetch("waypoint"))
      reached_route = position
      returned = cross(scene,route32.fetch("return"),dry: true)
      require!($game_player.direction==2,"Johto QA: direção da volta original da Rota 32 mudou")
      JohtoFalknerNativeBattleCheck.phase("ROUTE32_RETURNED")
      [gym_proof,{"before"=>before,"after"=>after,"bypass"=>old,
        "walk"=>[*reached_route,walk],"return"=>returned}]
    end
    doors << cross(scene, gates.fetch(3), dry: true)
    walks << dry_walk(violet_border)
    borders << cross_pbs(scene, violet_border, route_border, 6)
    2.times { |i| doors << cross(scene, gates.fetch(i+4), dry: true) }
    walks << dry_walk(south)
    {"doors" => doors, "walks" => walks, "borders" => borders, "tower" => reached,
     "returned" => position, "sprout" => sprout, "gym" => gym, "route32" => passage}
  end

  def self.sprout_segment(scene, config)
    enter, leave = config.fetch("doors")
    out = config.fetch("outside")
    entered = cross(scene, enter, dry: true)
    require!($game_map.width == 20 && $game_map.height == 16 && $game_map.tileset_name == "Inside",
             "Johto QA: a porta não carregou a planta Stage11 20×16 no Inside")
    steps = dry_walk(config.fetch("inside"))
    waypoint = position
    exited = cross(scene, leave, dry: true)
    require!(position == out, "Johto QA: saída da Torre não voltou à soleira de Violet")
    {"doors" => [entered,exited], "waypoint" => waypoint, "returned" => position,
     "walk_steps" => steps}
  end

  def self.gym_segment(scene, config,state)
    enter, leave = config.fetch("doors")
    out = config.fetch("outside")
    approach = dry_walk(out)
    entered = cross(scene, enter, dry: true)
    require!($game_map.width == 20 && $game_map.height == 16 && $game_map.tileset_name == "Inside",
             "Johto QA: a porta não carregou a planta Stage11 do ginásio")
    interior = dry_walk(config.fetch("inside"))
    waypoint = position
    falkner = $game_map.events.fetch(2)
    require!([falkner.x,falkner.y] == [10,5] && falkner.character_name == "NPC_HGSS_Falkner" &&
             falkner.list.map(&:code) == [355,0], "Johto QA: a posição/sprite/handler do Falkner diverge")
    teams = [[[:PIDGEY,9],[:PIDGEOTTO,11]],
             [[:PIDGEY,11],[:PIDGEOTTO,11],[:HOOTHOOT,11],[:SPEAROW,11]]]
    teams.each_with_index do |expected, version|
      data = GameData::Trainer.get(:BLUE_JOHTO_FALKNER, "Falkner", version)
      npc = data.to_trainer
      require!(npc.is_a?(NPCTrainer) && npc.party.map { |p| [p.species,p.level] } == expected &&
               npc.party.all? { |p| !p.moves.empty? },
               "Johto QA: equipe nativa do Falkner não compilou a versão #{version}")
    end
    combat=scene_stage("Falkner") { JohtoFalknerNativeBattleCheck.run(scene,falkner,waypoint,teams,state) }
    exited = cross(scene, leave, dry: true)
    require!(position == out, "Johto QA: saída do Ginásio não voltou à rua de Violet")
    {"doors"=>[entered,exited],"waypoint"=>waypoint,"returned"=>position,
     "walk_steps"=>[approach,interior],"profiles"=>teams.length,"combat"=>combat}
  end

  def self.deny_border(scene,edge)
    n=dry_walk(edge)
    require!(!$game_map.valid?(edge[1],edge[2]+1) && !$game_player.passable?(edge[1],edge[2],2),
             "Johto QA: a borda PBS antiga ainda permite contornar Zephyr")
    # Stock Game_Player starts a bump timer with no coordinate change. Finish
    # it here before dispatching the next attempt or real footstep; otherwise
    # two animations can overlap and make the step callback count ambiguous.
    measure_foot_action(:bump,edge) do
      $game_player.move_generic(2,true)
      require!(position==edge && $game_player.moving? &&
               $game_player.instance_variable_get(:@bumping)==true,
               "Johto QA: a tentativa bloqueada não iniciou o bump nativo")
      finish_foot_animation
    end
    scene.updateMaps
    scene.updateSpritesets
    Graphics.update
    require!(position==edge && !$game_temp.player_transferring && !pbMapInterpreter.running?,
             "Johto QA: tentativa de cruzar a costura antiga mudou de mapa")
    [*position,n]
  end

  def self.route32_gate(scene,row,allowed)
    src,n,t,dst,a=row.values_at("source","event","threshold","destination","arrival")
    call="BlueJohtoPilot.violet_south_gate(#{dst}, #{a[0]}, #{a[1]}, 6)"
    require!(position[0]==src && BlueJohtoViolet.badge_earned? == allowed && !$game_switches[96],
             "Johto QA: estado de badge ou mapa incorreto no gate")
    ev=$game_map.events.fetch(n)
    require!([ev.x,ev.y]==t && ev.trigger==1 && ev.list.map(&:code)==[355,0] &&
             ev.list.first.parameters==[call],"Johto QA: gate não é o handler existente")
    moves=path_to(t,dry: true)
    require!(!moves.empty? && !pbMapInterpreter.running?,"Johto QA: não andou até o gate")
    moves.each { |dir| step(dir); on_foot! }
    require!(position==[src,*t] && ev.starting,"Johto QA: chegada ao evento não acionou o gate")
    expected=allowed ? [dst,*a] : [src,*t]
    update_gate = lambda do
      JohtoFalknerNativeBattleCheck.route_gate_dialogue do
        deadline=System.uptime+35
        loop do
          Graphics.update
          Input.update
          scene.update
          break if !ev.starting && !pbMapInterpreter.running?
          require!(System.uptime < deadline,"Johto QA: gate de Violet não retornou")
        end
      end
    end
    _,lines=scene_stage(allowed ? "Route32 after badge" : "Route32 before badge") do
      if allowed
        # V11 observed the stock Game_Player update counting the automatic
        # scripted transfer's arrival. Don't count it as walking or allow it
        # on the denied gate, arbitrary position, or any 201 door.
        measure_foot_action(:landing,expected,&update_gate)
      else
        update_gate.call
      end
    end
    require!(position==expected && !$game_temp.player_transferring &&
             (allowed ? lines.empty? && $game_player.direction==6 : lines.length==1),
             "Johto QA: passagem física ou recusa do gate divergiu")
    [*position,moves.length]
  end

  def self.start_new
    # DECADES bypasses the public regional selection and follows QA System.
    if defined?(BlueRegionStart)
      require!(BlueRegionStart.request_initial("DECADES"), "Johto QA: início isolado indisponível")
    end
    Game.start_new
  end

  def self.safe_slot_path(slot)
    require!(File.realpath(@qa_saves).downcase == @qa_saves.downcase &&
             SaveData::SAVE_DIR == @qa_saves, "Johto QA: pasta de saves redirecionada")
    path = File.expand_path(SaveData.get_full_path(slot))
    require!(File.dirname(path).downcase == @qa_saves.downcase &&
             File.basename(path) == "#{slot}.rxdata", "Johto QA: slot fora da pasta sintética")
    path
  end

  def self.require_synthetic_file(path)
    info = File.lstat(path)
    require!(info.file? && !info.symlink? && info.nlink == 1 &&
             File.realpath(path).downcase == path.downcase && (1..67_108_864).cover?(info.size),
             "Johto QA: arquivo sintético irregular")
    path
  end

  def self.manual_before_walk
    manual = require_synthetic_file(safe_slot_path(SYNTHETIC_SLOT))
    require!(Dir.children(@qa_saves).sort == [File.basename(manual)],
             "Johto QA: a caminhada deve começar com somente o save sintético de New Bark")
    File.binread(manual)
  end

  # Observe, do not replace, the pinned native step callback / save routine.
  # The harness calls Game.start_new without unloading data after New Bark;
  # Essentials may keep the same in-memory Player and its small step remainder.
  module StockStepTrace
    def trigger(event, *args)
      return super unless event == :on_player_step_taken && JohtoOpeningNativeCheck.autosave_audit
      from,caller=caller_locations(1,2)
      JohtoOpeningNativeCheck.trace_stock_step(from,caller) { super }
    end
  end

  module StockSaveTrace
    def auto_save
      return super unless JohtoOpeningNativeCheck.autosave_audit
      from = caller_locations(1,1).first
      JohtoOpeningNativeCheck.trace_stock_save(from) { super }
    end
  end

  def self.autosave_audit; @autosave_audit; end

  def self.begin_autosave_audit(start_count)
    method = Game.method(:auto_save)
    # A prior isolated New Game can leave this exact QA observer installed.
    method = method.super_method if method.owner.equal?(StockSaveTrace)
    file, line = method&.source_location
    require!(SaveData::AUTO_SLOTS == AUTO_SLOTS && file && line == 564 &&
             File.basename(file).end_with?("Auto Multi Save.rb") &&
             (0...AUTO_EVERY).cover?(start_count) && !@autosave_audit,
             "Johto QA: plugin/cadência de autosave não corresponde à fonte fixada")
    # The dispatched callback is the one that pbOnStepTaken calls nine
    # lines into the reviewed stock Essentials method (same VM script label).
    step_file, step_line=Object.instance_method(:pbOnStepTaken).source_location
    player_file, player_line=Game_Player.instance_method(:update_event_triggering).source_location
    require!(step_file && step_line && player_file && player_line,
             "Johto QA: cadeia nativa de callback de passos não reconhecida")
    @autosave_audit = {step_file: step_file, step_dispatch_line: step_line+9,
                       player_file: player_file, player_dispatch_line: player_line+9,
                       start: start_count, steps: 0, thresholds: [], active: false, source: file,
                       walk: 0, bumps: [], landings: [], action: nil, scene_stage: "spawn",
                       save_count: $game_system.save_count}
    EventHandlers.singleton_class.prepend(StockStepTrace)
    Game.singleton_class.prepend(StockSaveTrace)
  end

  # Account one native callback per real forward move. A blocked bump is an
  # explicit second kind of action: unchanged tile, +0 walk distance and +1
  # stock bump statistic. The gated arrival is a third kind: map changes but
  # no distance or bump, with its own exact expected destination.
  def self.measure_foot_action(kind,tile)
    a=@autosave_audit
    return yield unless a
    start=position
    distance, bumps = $stats.distance_walked, $stats.bump_count
    require!(!a[:action] && !$game_player.moving? && [:walk,:bump,:landing].include?(kind) &&
             (kind!=:landing || (a[:scene_stage]=="Route32 after badge" &&
                                 a[:landings].empty? && start[0]!=tile[0])),
             "Johto QA: ação a pé começou com outra animação ativa em #{start.inspect}")
    a[:action]={kind: kind,tile: tile,hits: 0}
    result=yield
    need_stats=[distance+(kind==:walk ? 1 : 0),bumps+(kind==:bump ? 1 : 0)]
    require!(!$game_player.moving? && position==tile &&
             (kind!=:bump || start==tile) && [$stats.distance_walked,$stats.bump_count]==need_stats &&
             a[:action][:hits]==1,
             "Johto QA: #{kind} em #{tile.inspect} não correspondeu ao callback/estatística nativa")
    case kind
    when :bump then a[:bumps] << tile
    when :landing then a[:landings] << tile
    when :walk then a[:walk] += 1
    end
    result
  ensure
    a[:action]=nil if a
  end

  def self.scene_stage(label)
    a=@autosave_audit
    return yield unless a
    original=a[:scene_stage]
    a[:scene_stage]=label
    yield
  ensure
    a[:scene_stage]=original if a
  end

  def self.trace_stock_step(from,caller)
    a = @autosave_audit
    action=a[:action]
    require!(action && action[:hits]==0 && position==action[:tile],
             "Johto QA: tick extra em #{a[:scene_stage]} #{position.inspect}, esperado #{action.inspect}")
    require!(from && from.base_label=="pbOnStepTaken" && from.path==a.fetch(:step_file) &&
             from.lineno==a.fetch(:step_dispatch_line) && caller &&
             caller.base_label=="update_event_triggering" && caller.path==a.fetch(:player_file) &&
             caller.lineno==a.fetch(:player_dispatch_line),
             "Johto QA: tick não veio de pbOnStepTaken nativo em #{a[:scene_stage]}")
    require!(!a.fetch(:active) && !$PokemonGlobal.ice_sliding &&
             ($player.autosave_steps || 0) == (a.fetch(:start)+a.fetch(:steps)) % AUTO_EVERY,
             "Johto QA: contador de autosave mudou fora do callback nativo")
    action[:hits] += 1
    a[:steps] += 1
    a[:active] = true
    before = a.fetch(:thresholds).length
    result = yield
    total = a.fetch(:start) + a.fetch(:steps)
    require!($player.autosave_steps == total % AUTO_EVERY &&
             a.fetch(:thresholds).length == before + (total % AUTO_EVERY == 0 ? 1 : 0),
             "Johto QA: um passo nativo não usou a cadência de 300")
    result
  ensure
    a[:active] = false if a
  end

  def self.trace_stock_save(from)
    a = @autosave_audit
    hit = a.fetch(:start)+a.fetch(:steps)
    require!(a.fetch(:active) && from.path == a.fetch(:source) && from.lineno == 44 &&
             $player.autosave_steps == 0 && hit == (a.fetch(:thresholds).length+1)*AUTO_EVERY &&
             a.fetch(:thresholds).length < AUTO_SLOTS.length,
             "Johto QA: tentativa de autosave fora do callback nativo fixado (passo #{hit})")
    path = safe_slot_path(AUTO_SLOTS.fetch(a.fetch(:thresholds).length))
    require!(!File.exist?(path) && !File.symlink?(path),
             "Johto QA: slot sintético apareceu antes do callback nativo")
    at = position[0]
    result = yield
    require!(result == true && $game_system.save_count == a.fetch(:save_count)+a.fetch(:thresholds).length+1,
             "Johto QA: contador de saves nativo não bate com o callback de autosave")
    require_synthetic_file(path)
    a[:thresholds] << [hit, at]
    result
  end

  def self.verify_walk_autosave(manual_before, allowed_maps, steps, denied_tiles, landing)
    a = @autosave_audit
    start, native, witnessed = a.values_at(:start,:steps,:thresholds)
    ending = (start+native) % AUTO_EVERY
    count = (start+native) / AUTO_EVERY
    bumps,landings=a.values_at(:bumps,:landings)
    require!(denied_tiles.length==2 && denied_tiles.uniq.length==2 && bumps==denied_tiles &&
             landings==[landing] && (600...900).cover?(steps) && a.fetch(:walk)==steps &&
             native==steps+bumps.length+landings.length &&
             [2,3].include?(count) &&
             $player.autosave_steps == ending && $game_system.save_count == a.fetch(:save_count)+count &&
             witnessed.map(&:first) == (1..count).map { |n| n*AUTO_EVERY },
             "Johto QA: divergência de cadência (New Bark=#{start}, percurso=#{steps}, ticks=#{native}, "              "limiares=#{witnessed.map(&:first).inspect}, restante=#{$player.autosave_steps.inspect})")
    manual = safe_slot_path(SYNTHETIC_SLOT)
    autos = AUTO_SLOTS.take(count).map { |slot| safe_slot_path(slot) }
    names = Dir.children(@qa_saves).sort
    expected = [manual, *autos].map { |p| File.basename(p) }.sort
    require!(names == expected,
             "Johto QA: inventário sintético diverge (Auto 1–3 presentes: #{AUTO_SLOTS.map { |slot| names.include?(slot+'.rxdata') }}; "              "total=#{names.length}, esperado=#{expected.length}, New Bark=#{start}, ticks=#{native})")
    require!(File.binread(require_synthetic_file(manual)) == manual_before,
             "Johto QA: a caminhada modificou o save manual sintético de New Bark")
    autos.each_with_index do |path,i|
      saved = SaveData.read_from_file(require_synthetic_file(path))
      map = saved[:map_factory]&.map&.map_id if saved.is_a?(Hash)
      require!(saved.is_a?(Hash) && allowed_maps.include?(map) && map == witnessed[i][1] &&
               saved[:player]&.autosave_steps == 0 && saved[:game_system]&.save_count == a.fetch(:save_count)+i+1,
               "Johto QA: autosave sintético não contém o mapa/contador do callback observado")
    end
    [start,native,ending,count,bumps.length,landings.length]
  end

  def self.route_segment(config, r30, violet_config, sprout_config, gym_config,route32,opening_steps)
    spawn, city, rows = config.values_at("spawn", "city", "doors")
    original = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    manual_before = manual_before_walk
    opening_player = $player
    require!((1...AUTO_EVERY).cover?(opening_steps) && opening_player.autosave_steps == opening_steps,
             "Johto QA: a contagem dos seis passos de porta não coincide com o Player sintético")
    begin
      # Start a second synthetic New Game directly on the documented east road.
      # Only this temporary System is overridden; both gates below are real events.
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = spawn
      start_new
      require!(position == spawn, "Johto QA: início no lado leste da Rota 29 errado")
      start_count = ($player.autosave_steps || 0)
      require!(start_count == ($player.equal?(opening_player) ? opening_steps : 0),
               "Johto QA: contador inicial não veio do Player sintético de New Bark")
      begin_autosave_audit(start_count)
      scene = Scene_Map.new
      $scene = scene
      scene.createSpritesets
      Graphics.transition(0)
      out = cross(scene, rows.fetch(0), dry: true)
      town_steps = dry_walk(city)
      reached_city = position
      extension = route30_segment(scene, city, r30, violet_config, sprout_config, gym_config,route32)
      back = cross(scene, rows.fetch(1), dry: true)
      east_steps = dry_walk(spawn)
      steps = out.fetch("steps") + town_steps + back.fetch("steps") + east_steps +
              extension.fetch("walks").sum + extension.fetch("borders").length
      v = extension.fetch("violet")
      steps += v.fetch("doors").sum { |row| row.fetch("steps") } + v.fetch("walks").sum +
               v.fetch("borders").length
      tower = v.fetch("sprout")
      steps += tower.fetch("doors").sum { |row| row.fetch("steps") } + tower.fetch("walk_steps")
      gym = v.fetch("gym")
      steps += gym.fetch("doors").sum { |row| row.fetch("steps") } + gym.fetch("walk_steps").sum
      passage = v.fetch("route32")
      steps += passage.fetch("bypass").sum(&:last) + passage.fetch("before").last +
               passage.fetch("after").last + passage.fetch("walk").last +
               passage.fetch("return").fetch("steps")
      maps = [spawn[0], city[0], *r30.map(&:first), v.fetch("tower")[0],
              tower.fetch("waypoint")[0], gym.fetch("waypoint")[0],passage.fetch("walk")[0]].uniq
      gate=route32.fetch("gate")
      autosaves = verify_walk_autosave(manual_before,maps,steps,route32.fetch("bypass"),
                                      [gate.fetch("destination"),*gate.fetch("arrival")])
      {"spawn" => spawn, "city" => reached_city, "finish" => position, "walks" => [town_steps, east_steps],
       "doors" => [out, back], "r30" => extension, "synthetic_autosaves" => autosaves}
    ensure
      @autosave_audit = nil
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = original
      scene.dispose if scene
    end
  end

  def self.save_and_reload
    expected = position
    slot = SYNTHETIC_SLOT
    path = safe_slot_path(slot)
    require!(!File.exist?(path) && !File.symlink?(path),
             "Johto QA: arquivo de save preexistente ou fora da pasta temporária")
    require!(Game.save(slot) && File.file?(path) && File.size(path) > 0,
             "Johto QA: Game.save não gravou o estado")
    saved = SaveData.read_from_file(require_synthetic_file(path))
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
    require!(lines.length == 41 && lines.pop == "" && lines.shift == "JOHTO_SMOKE_CONFIG_V7",
             "Johto QA: formato de entrada errado")
    token = lines.shift
    require!(token.match?(/\A[a-f0-9]{24}\z/), "Johto QA: token inválido")
    spawn = integers(lines.shift, 3)
    route = integers(lines.shift, 3)
    city = integers(lines.shift, 3)
    doors = lines.take(8).map { |line| door_from(line) }
    { "token" => token, "spawn" => spawn, "doors" => doors.take(6),
      "r29" => { "spawn" => route, "city" => city, "doors" => doors.drop(6) },
      "r30" => lines[8,5].map { |line| integers(line, 3) },
      "violet" => { "route_border" => integers(lines[13], 3), "violet_border" => integers(lines[14], 3),
                    "tower" => integers(lines[15], 3), "doors" => lines[16,6].map { |line| door_from(line) } },
      "sprout" => { "outside" => integers(lines[22], 3), "inside" => integers(lines[23], 3),
                    "doors" => lines[24,2].map { |line| door_from(line) } },
      "gym" => { "outside" => integers(lines[26], 3), "inside" => integers(lines[27], 3),
                 "doors" => lines[28,2].map { |line| door_from(line) } },
      "route32" => { "gate" => door_from(lines[30]),"return" => door_from(lines[31]),
                     "waypoint" => integers(lines[32],3),
                     "bypass" => lines[33,2].map { |line| integers(line,3) } } }
  end

  def self.door_from(line)
    map, event, x, y, target, nx, ny = integers(line, 7)
    { "source" => map, "event" => event, "threshold" => [x, y],
      "destination" => target, "arrival" => [nx, ny] }
  end

  def self.door_row(door)
    [door.fetch("source"), door.fetch("event"), *door.fetch("arrived"), door.fetch("steps")].join(",")
  end

  def self.write_proof(path, token, start, saved, doors, route)
    rows = ["JOHTO_SMOKE_RESULT_V12", token, start.join(","), saved.join(",")]
    rows.concat((doors + route.fetch("doors")).map { |door| door_row(door) })
    rows.concat(route.values_at("spawn", "city", "finish", "walks").map { |pos| pos.join(",") })
    extension = route.fetch("r30")
    rows.concat(extension.fetch("borders").map { |fields| fields.join(",") })
    rows.concat(extension.values_at("reached", "returned", "walks").map { |fields| fields.join(",") })
    rows << route.fetch("synthetic_autosaves").join(",")
    violet = extension.fetch("violet")
    rows.concat(violet.fetch("doors").map { |door| door_row(door) })
    rows.concat(violet.fetch("borders").map { |fields| fields.join(",") })
    rows.concat(violet.values_at("tower", "returned", "walks").map { |fields| fields.join(",") })
    tower = violet.fetch("sprout")
    rows.concat(tower.fetch("doors").map { |door| door_row(door) })
    rows.concat(tower.values_at("waypoint", "returned").map { |fields| fields.join(",") })
    rows << tower.fetch("walk_steps").to_s
    gym = violet.fetch("gym")
    rows.concat(gym.fetch("doors").map { |door| door_row(door) })
    rows.concat(gym.values_at("waypoint", "returned","walk_steps").map { |fields| fields.join(",") })
    rows << gym.fetch("profiles").to_s
    combat = gym.fetch("combat")
    rows << combat.values_at("version","decision","choices","ko","awarded","refused","runs").join(",")
    rows << combat.fetch("foes").map { |species,lv| "#{species}:#{lv}" }.join(",")
    passage=violet.fetch("route32")
    rows.concat(passage.fetch("bypass").map { |row| row.join(",") })
    rows.concat(passage.values_at("before","after","walk").map { |row| row.join(",") })
    rows << door_row(passage.fetch("return"))
    File.binwrite(path, rows.join("\n") + "\n")
  end

  def self.run(config_file, proof_file)
    config = read_config(config_file)
    start = config.fetch("spawn")
    require!([$data_system.start_map_id, $data_system.start_x, $data_system.start_y] == start,
             "Johto QA: System.rxdata não aponta para o quarto")
    start_new
    require!(($player.autosave_steps || 0) == 0, "Johto QA: Novo Jogo abriu com autosave antigo")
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
    scene.dispose
    scene = nil
    route = route_segment(config.fetch("r29"), config.fetch("r30"), config.fetch("violet"),
                          config.fetch("sprout"),config.fetch("gym"),config.fetch("route32"),
                          doors.sum { |d| d.fetch("steps") })
    write_proof(proof_file, config.fetch("token"), start, saved, doors, route)
  ensure
    scene.dispose if scene
  end
end
