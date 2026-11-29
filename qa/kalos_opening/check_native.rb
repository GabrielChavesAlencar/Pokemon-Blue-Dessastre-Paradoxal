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

  def self.run_links
    root = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    raise "Kalos fixture: invalid private namespace" unless File.basename(root)=="kalos-native-drafts"
    lines = File.readlines(File.join(root,"transfer-fixture.csv"),chomp:true)
    rows = lines.map { |line| line.split(",").map { |v| Integer(v,10) } }
    expected = [[98001,98002],[98002,98001],[98002,98003],[98003,98002]]
    raise "Kalos fixture: invalid links" unless rows.size==4 && rows.all? { |row| row.size==7 } &&
      rows.map { |row| [row[0],row[4]] }.sort==expected
    stage("BEFORE_BOOTUP")
    SaveData.initialize_bootup_values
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
    $map_factory.setup(98003)
    raise "Kalos fixture: disabled route must not have an event" if
      $game_map.events.values.any? { |event| [event.x,event.y]==[14,13] }
    require_qa(reopened.keys.sort==[98001,98002,98003],"not all maps reopened")
    File.write(File.join(root,"save-proof.txt"),"KALOS_KA02_THREE_FIXTURE_SAVES_REOPEN_OK:3")
    File.write(File.join(root,"link-proof.txt"),"KALOS_KA02_FOUR_NATIVE_TRANSFERS_OK:4")
  end

end
