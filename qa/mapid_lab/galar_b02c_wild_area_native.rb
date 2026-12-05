# Draft: activate only in the dedicated hosted disposable Windows fixture.
module BlueMapIDGalarWildAreaCorridor
  MARKER = "MAPID_GALAR_B02C_WILD_AREA_NATIVE_ROUNDTRIP_OK".freeze
  IDS = [7038,7039,7042,7002].freeze
  START = [7038,28,12].freeze
  FINISH = [7002,51,11].freeze
  NATIVE_LINKS = [[7038,"N",15,7039,"S",25],[7039,"N",39,7042,"S",39],
                  [7042,"N",34,7002,"S",51]].freeze
  GRAPH = "Data/map_connections.dat".freeze
  INPUT = "Data/blue-galar-b02c-wild-area-links.txt".freeze
  MOVES = "Data/blue-galar-b02c-wild-area-walk.txt".freeze
  VECS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.need(ok,message)
    raise message unless ok
  end

  # Fail rather than let any unexpected save writer run in the disposable fixture.
  # This guard is not shipped or loaded by a normal game.
  module SaveRefusal
    def save_to_file(*)
      raise "unexpected SaveData.save_to_file during Galar terrain-only proof"
    end
  end

  def self.isolate_stock_autosave
    removed=EventHandlers.remove(:on_player_step_taken,:auto_save)
    need(removed.is_a?(Proc) && removed.source_location==["[Auto Multi Save] Auto Multi Save.rb",37],
         "unexpected native autosave callback on pinned fixture")
    SaveData.singleton_class.prepend(SaveRefusal)
  end

  def self.no_saves(saves, save_count, label)
    need(Dir.empty?(saves) && $game_system.save_count==save_count,
         "#{label}: unexpected save; files=#{Dir.children(saves).size}, save_count=#{$game_system.save_count}")
  end

  def self.trace(msg)
    puts msg
    File.binwrite(File.join(@profile,"stage.txt"),msg+"\n")
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? && !$game_temp.player_transferring &&
      $map_factory.equal?(@factory)
  end

  def self.drive(d,want = nil,blocked = false)
    before = pos
    dx,dy = VECS.fetch(d)
    local_target = [before[0],before[1]+dx,before[2]+dy]
    want ||= local_target
    cross = before[0] != want[0]
    need(idle? && $game_map.valid?(*local_target.values_at(1,2)) != cross &&
         $game_player.passable?(before[1],before[2],d) == !blocked,
         "wrong native walking permission from #{before.inspect} facing #{d}")
    $game_player.move_generic(d,true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline,"native movement timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos == (blocked ? before : want) && idle?,
         "wrong native position: from #{before.inspect}, d=#{d}, want=#{want.inspect}, got=#{pos.inspect}, blocked=#{blocked}")
    if blocked
      @blocked += 1
    else
      @steps += 1
      @crossings += 1 if cross
    end
  end

  def self.walk_rows
    raw=File.binread(MOVES)
    need(raw.bytesize < 12000 && raw.match?(/\A(?:[2486],(?:7038|7039|7042|7002),[0-9]{1,2},[0-9]{1,2}\n){318}\z/),
         "unexpected isolated native movement fixture")
    raw.lines.map { |row| row.strip.split(",").map { |s| Integer(s,10) } }
  end

  def self.closed_north
    drive(8,nil,true)
    $game_player.turn_generic(8)
    need(!$game_player.check_event_trigger_there([0]) && idle?,
         "a station or lift unexpectedly accepted Action")
  end

  def self.run
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_WILD_PROFILE"))
    saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_WILD_NONCE")
    phase=ENV.fetch("BLUE_GALAR_WILD_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-galar-wild-area-profile") &&
         File.dirname(saves).casecmp?(@profile) && Dir.empty?(saves) &&
         token.match?(/\A[0-9a-f]{24}\z/),"not the runner's empty isolated profile")
    if phase=="compile"
      need(IDS.none? { |id| File.exist?("Data/Map#{id}.rxdata") } &&
           !File.exist?(INPUT) && !File.exist?(MOVES), "overlay mounted before Kanto compile")
      File.binwrite(File.join(@profile,"baseline.txt"),[token,"prepared_without_galar"].join(","))
      return
    end
    need(phase=="walk","unknown isolated native phase")
    rows=walk_rows
    infos=load_data("Data/MapInfos.rxdata")
    outside=load_data("Data/Map276.rxdata").tileset_id
    need(IDS.all? { |id|
      map=load_data("Data/Map#{id}.rxdata")
      infos.key?(id) && map.tileset_id==outside && map.events.empty? && map.encounter_list.empty?
    } && ([7000,7001,7011,7012,7023,7043,7044,7047]&infos.keys).empty?,
         "wrong terrain palette, forged event or another Galar test scope present")
    original=File.binread(GRAPH)
    legacy=load_data(GRAPH)
    need(legacy.is_a?(Array) && legacy.none? { |row| !(row.values_at(0,3)&IDS).empty? },
         "a fixture ID was linked before this native sandbox")
    $DEBUG=false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    isolate_stock_autosave
    Game.start_new
    save_count=$game_system.save_count
    no_saves(saves,save_count,"initial placement")
    $game_system.encounter_disabled=true
    begin
      trace("compile only the three detached Wild Area links")
      Compiler.send(:compile_connections,INPUT)
      need(load_data(GRAPH)==NATIVE_LINKS,"compiler changed a proposed seam record")
      save_data(legacy+NATIVE_LINKS,GRAPH)
      need(load_data(GRAPH)==legacy+NATIVE_LINKS,"compiled connections differ from the planned three")
      MapFactoryHelper.clear
      need(NATIVE_LINKS.all? { |a,_,_,b,_,_|
          MapFactoryHelper.mapsConnected?(a,b) && MapFactoryHelper.mapsConnected?(b,a)
        }, "a native seam is not symmetric")
      $map_factory.setup(START[0])
      $game_player.moveto(*START.drop(1))
      @factory=$map_factory
      @steps=@blocked=@crossings=0
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos==START && idle?,"incorrect detached placement")
      trace("reject station Action and walk three outward seams")
      closed_north
      order=[START[0]]
      rows.first(159).each do |d,id,x,y|
        previous=pos[0]
        drive(d,[id,x,y])
        order << id unless previous==id
      end
      need(pos==FINISH && order==IDS && @steps==159 && @crossings==3 && @blocked==1,
           "wrong outward witness: pos=#{pos.inspect}, order=#{order.inspect}, steps=#{@steps}, seams=#{@crossings}, blocks=#{@blocked}")
      no_saves(saves,save_count,"outbound")
      trace("reject sealed lift Action and walk back across all three seams")
      closed_north
      rows.last(159).each do |d,id,x,y|
        previous=pos[0]
        drive(d,[id,x,y])
        order << id unless previous==id
      end
      need(pos==START && order==IDS+IDS.reverse.drop(1) && @steps==318 && @crossings==6 && @blocked==2,
           "wrong return witness: pos=#{pos.inspect}, order=#{order.inspect}, steps=#{@steps}, seams=#{@crossings}, blocks=#{@blocked}")
      no_saves(saves,save_count,"round trip")
    ensure
      File.binwrite(GRAPH,original)
      MapFactoryHelper.clear
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    need(File.binread(GRAPH)==original,"scratch graph not preserved")
    no_saves(saves,save_count,"after graph restoration")
    File.binwrite(File.join(@profile,"terrain.txt"),[token,MARKER,*order,@steps,@crossings,@blocked,0].join(","))
  end
end
