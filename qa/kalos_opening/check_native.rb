# Runs only in the temporary CI copy. No gameplay transfer is authorized here.
module KalosDetachedMapsQA
  CONFIG = {
    "QUARTO" => [9,6,7,[2,1,760]],
    "TERREO" => [11,7,7,[3,1,1287]],
    "VANIVILLE" => [19,14,5,[14,13,401]]
  }.freeze
  def self.run
    root = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    raise "invalid QA directory" unless File.basename(root) == "kalos-native-drafts"
    data = File.binread("Data/blue-kanto-install.json")
    index = data.match(/"maps"\s*:\s*\{([^}]*)\}/m)[1]
    CONFIG.each do |label, (w,h,role,cell)|
      map_id = index.match(/"#{role}"\s*:\s*(\d+)/)[1].to_i
      old = load_data(format("Data/Map%03d.rxdata",map_id))
      map = Marshal.load(File.binread(File.join(root,"#{label}.rxdata")))
      unless map.is_a?(RPG::Map) && map.width==w && map.height==h &&
             map.tileset_id==old.tileset_id && map.events.empty? && map.encounter_list.empty? &&
             map.data.xsize==w && map.data.ysize==h && map.data.zsize==3 &&
             map.data[cell[0],cell[1],0]==cell[2]
        raise "invalid native Kalos draft #{label}"
      end
    end
    File.write(File.join(root,"native-proof.txt"),"KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3")
    expected = {"R01"=>5,"AQUACORDE"=>5,"R02"=>9,"FLORESTA"=>24,"R03"=>9,
                "SANTALUNE"=>5,"CENTRO"=>11,"GINASIO"=>28}
    rows=File.readlines(File.join(root,"detached-geometry.csv"),chomp:true)
    require_qa(rows.size==expected.size,"detached count differs")
    rows.each do |line|
      label,*args=line.split(",")
      role,w,h,x,y,tile=args.map { |v| Integer(v,10) }
      require_qa(expected.delete(label)==role,"wrong or duplicate detached role")
      map_id=index.match(/"#{role}"\s*:\s*(\d+)/)[1].to_i
      base=load_data(format("Data/Map%03d.rxdata",map_id))
      other=Marshal.load(File.binread(File.join(root,"#{label}.rxdata")))
      require_qa(other.is_a?(RPG::Map) && other.width==w && other.height==h &&
                 other.data.xsize==w && other.data.ysize==h && other.data.zsize==3 &&
                 other.tileset_id==base.tileset_id && other.events.empty? &&
                 other.encounter_list.empty? && other.data[x,y,0]==tile,
                 "detached layout differs in engine")
    end
    require_qa(expected.empty?,"missing detached role")
    File.write(File.join(root,"native-detached-extension.txt"),"KALOS_KA02_ALL_ANONYMOUS_NATIVE_LOAD_OK:11")

  end
  def self.stage(name)
    File.open("Data/kalos-anonymous-stage.txt","a") { |f| f.puts(name) }
  end

  def self.require_qa(condition,message)
    raise "Kalos fixture: #{message}" unless condition
  end

  def self.disposable_reopen(expected)
    slot = "Kalos Portal Fixture #{expected[0]}"
    path = SaveData.get_full_path(slot)
    require_qa(!File.exist?(path),"fixture slot was not fresh")
    begin
      require_qa(Game.save(slot) && File.file?(path),"native save failed")
      saved = SaveData.read_from_file(path)
      require_qa(saved.is_a?(Hash) && saved[:global_metadata],"missing native save fields")
      SaveData.mark_values_as_unloaded
      Game.load(saved)
      require_qa([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==expected,
                 "reopen changed map position or facing")
    ensure
      File.delete(path) if File.file?(path)
    end
  end

  def self.run_links(initialize_boot=true)
    root = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    raise "Kalos fixture: invalid private namespace" unless File.basename(root)=="kalos-native-drafts"
    lines = File.readlines(File.join(root,"transfer-fixture.csv"),chomp:true)
    rows = lines.map { |line| line.split(",").map { |v| Integer(v,10) } }
    edges = (98001..98008).map { |id| [id,id+1] } + [[98009,98010],[98009,98011]]
    expected=(edges+edges.map(&:reverse)).sort
    require_qa(rows.size==20 && rows.all? { |row| row.size==7 } &&
               rows.map { |row| [row[0],row[4]] }.sort==expected,"invalid corridor links")
    stage("BEFORE_BOOTUP")
    SaveData.initialize_bootup_values if initialize_boot
    stage("BOOTUP_READY")
    require_qa(BlueRegionStart.request_initial("DECADES"),"could not select neutral start")
    Game.start_new
    stage("GAME_READY")
    $game_system.encounter_disabled=true
    directions = {[0,1]=>2,[-1,0]=>4,[1,0]=>6,[0,-1]=>8}
    reopened = {}
    rows.each_with_index do |(map,id,x,y,dest,dx,dy),index|
      stage("MAP_SETUP_#{index}")
      $map_factory.setup(map)
      stage("MAP_READY_#{index}")
      event = $game_map.events[id]
      require_qa(event && event.trigger==1,"missing touch event")
      require_qa($game_map.valid?(x,y),"invalid approach tile")
      direction = directions[[event.x-x,event.y-y]]
      require_qa(direction,"touch point is not adjacent")
      $game_player.moveto(x,y)
      $game_map.events.each_value(&:clear_starting)
      # Outdoor tiles can request field sprites during native movement.
      # Own an actual scene for the current map and dispose it before load.
      scene = Scene_Map.new
      previous_scene = $scene
      begin
        $scene = scene
        scene.send(:createSpritesets)
        stage("MOVE_#{index}")
        $game_player.move_generic(direction,true)
        until_ticks = System.uptime+4
        until event.starting || System.uptime>=until_ticks
          break unless $game_player.moving? || $game_player.jumping?
          Graphics.update
          $game_player.update
        end
        require_qa(event.starting,"native movement did not start touch event")
        stage("TOUCH_#{index}")
        interpreter = pbMapInterpreter
        require_qa(!interpreter.running? && !$game_temp.player_transferring,"interpreter busy")
        interpreter.setup_starting_event
        require_qa(interpreter.running? && interpreter.instance_variable_get(:@event_id)==id,"wrong event selected")
        until_ticks = System.uptime+4
        loop do
          interpreter.update
          break if $game_temp.player_transferring || !interpreter.running? || System.uptime>=until_ticks
          Graphics.update
          $game_player.update
          $game_map.update
        end
        actual = [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
        require_qa($game_temp.player_transferring && actual==[dest,dx,dy],"native command did not request correct landing")
        stage("REQUEST_#{index}")
      ensure
        scene.send(:disposeSpritesets)
        $scene = previous_scene
      end
      interpreter.command_end
      $game_temp.player_transferring=false
      if $game_temp.transition_processing
        $game_temp.transition_processing=false
        Graphics.transition(0)
      end
      $map_factory.setup(actual[0])
      $game_player.moveto(actual[1],actual[2])
      require_qa($game_map.map_id==dest && [$game_player.x,$game_player.y]==[dx,dy],"native landing changed")
      stage("LANDING_#{index}")
      unless reopened[dest]
        stage("SAVE_FIXTURE_#{index}")
        disposable_reopen([dest,dx,dy,$game_player.direction])
        reopened[dest] = true
        stage("REOPEN_FIXTURE_#{index}")
      end
    end
    require_qa(reopened.keys.sort==(98001..98011).to_a,"not all maps reopened")
    File.write(File.join(root,"save-proof.txt"),"KALOS_KA02_ELEVEN_FIXTURE_SAVES_REOPEN_OK:11")
    File.write(File.join(root,"link-proof.txt"),"KALOS_KA02_TWENTY_NATIVE_TRANSFERS_OK:20")
  end

end

# Disposable QA only. Called by a pinned published game boot, not packaged.

module KalosLegacyNativeQA
  REGIONS = %w[KANTO HOENN DECADES].freeze

  def self.check(value, why)
    raise "Kalos legacy save QA: #{why}" unless value
    value
  end

  def self.snapshot
    region = $PokemonGlobal.blue_regions
    {
      "point" => [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction],
      "center" => BlueRegionalRespawn.checkpoint,
      "escape" => $PokemonGlobal.escapePoint,
      "healing" => $PokemonGlobal.healingSpot,
      "current" => region&.fetch("current",nil),
      "remembered" => region&.fetch("regional_pokecenters",{}),
      "owner" => region&.fetch("regional_pokecenter_owner",nil)
    }
  end

  def self.set_disposable_center(point)
    id,x,y,dir = point
    $map_factory.setup(id)
    check($game_map.valid?(x,y),"invalid Center coordinates")
    $game_player.moveto(x,y)
    $game_player.direction = dir
    pbSetPokemonCenter
    check(BlueRegionalRespawn.checkpoint==point,"native Center setter differs")
  end

  def self.write_case(region, scratch)
    check(BlueRegionStart.request_initial(region),"published start missing #{region}")
    Game.start_new
    current = $PokemonGlobal.blue_regions&.fetch("current",nil)
    check(current == region || (region=="DECADES" && current.nil?), "wrong start region #{region}")
    pos = snapshot.fetch("point")
    center = BlueRegionalRespawn.fallback(region)
    check(center && BlueRegionalRespawn.valid?(center),"missing valid fallback #{region}")
    set_disposable_center(center)
    $map_factory.setup(pos[0])
    $game_player.moveto(pos[1],pos[2])
    $game_player.direction = pos[3]
    # Controlled saved locations from actual old map roles. These assignments
    # do not claim to play the original escape rope or healing event.
    $PokemonGlobal.escapePoint = pos.dup
    $PokemonGlobal.healingSpot = center[0,3]
    slot = "Kalos Legacy Disposable #{region}"
    intended = snapshot
    check(Game.save(slot),"native write failed #{region}")
    source = SaveData.get_full_path(slot)
    raw = File.binread(source)
    File.binwrite(File.join(scratch,"#{region}.save"),raw)
    File.binwrite(File.join(scratch,"#{region}.expected"),Marshal.dump(intended))
    File.delete(source)
  end

  def self.read_case(region, scratch)
    path = File.join(scratch,"#{region}.save")
    expected = Marshal.load(File.binread(File.join(scratch,"#{region}.expected")))
    raw = File.binread(path)
    state = SaveData.read_from_file(path)
    check(state.is_a?(Hash) && state.keys.include?(:global_metadata),"no native save schema #{region}")
    SaveData.mark_values_as_unloaded
    Game.load(state)
    actual = snapshot
    check(actual==expected,"save changed location or anchors #{region}")
    BlueRegionalRespawn.before_blackout!
    check(BlueRegionalRespawn.checkpoint==actual.fetch("center"),"blackout rerouted valid old Center #{region}")
    check(File.binread(path)==raw,"reader rewrote fixture #{region}")
  end

  def self.run(mode)
    scratch = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    check(File.basename(scratch)=="kalos-native-drafts","invalid fixture path")
    SaveData.initialize_bootup_values
    REGIONS.each do |region|
      mode == "before" ? write_case(region,scratch) : read_case(region,scratch)
    end
    receipt = mode == "before" ? "KALOS_SHADOW_BASELINE_NATIVE_SAVES_OK:3" : "KALOS_SHADOW_PRIOR_NATIVE_SAVES_OK:3"
    File.write(File.join(scratch,"shadow-#{mode}.txt"),receipt)
  end
end
