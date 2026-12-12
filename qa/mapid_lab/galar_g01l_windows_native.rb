# Actual Game.exe runner-only smoke; no product mount or personal save.
module BlueGalarG01LWindows
  MARKER="MAPID_GALAR_G01L_WINDOWS_GAME_EXE_POSTWICK_ROUTE1_OK".freeze
  PEERS=[7000,7011].freeze
  VECS={2=>[0,1,8],4=>[-1,0,6],6=>[1,0,4],8=>[0,-1,2]}.freeze

  def self.need(ok,message)
    raise message unless ok
  end

  def self.trace(text)
    puts text
    File.binwrite(File.join(@profile,"stage.txt"),text+"\n")
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring && $map_factory.equal?(@factory)
  end

  def self.drive(dir,expected=nil,blocked=false)
    before=pos
    dx,dy,_=VECS.fetch(dir)
    local=[before[0],before[1]+dx,before[2]+dy]
    expected ||= local
    crossing=expected[0]!=before[0]
    in_map=$game_map.valid?(local[1],local[2])
    permission=$game_player.passable?(before[1],before[2],dir)
    # For a deliberately blocked input the local probe can be outside the map.
    # The actual permission must still be false and subsequent position identical.
    shape_ok=blocked ? !crossing : (in_map!=crossing)
    need(idle? && shape_ok && permission==!blocked,
         "native input disagreed at #{before} dir=#{dir} in_map=#{in_map} crossing=#{crossing} " +
         "permission=#{permission} expected_blocked=#{blocked} idle=#{idle?}")
    # Seed advances only via Game_Player's real directional movement routine
    # and real Scene_Map frames; a move across the cap is not a QA teleport.
    $game_player.move_generic(dir,true)
    deadline=System.uptime+4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime<deadline,"native player motion timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos==(blocked ? before : expected) && idle?,"native move landed at #{pos}, expected #{expected}")
    if blocked
      @blocked+=1
    else
      @moves+=1
      @crossings << [before[0],*pos] if crossing
    end
  end

  def self.dry_path(dst)
    map=$game_map
    start=pos.values_at(1,2)
    home=[dst[0],dst[1]]
    queue=[start]
    pre={start=>nil}
    until queue.empty? || pre.key?(home)
      x,y=at=queue.shift
      VECS.each do |dir,(dx,dy,rev)|
        nx,ny=q=[x+dx,y+dy]
        next if pre.key?(q) || !map.valid?(nx,ny) || map.terrain_tag(nx,ny).id==:TallGrass
        next if !map.passable?(x,y,dir,$game_player) || !map.passable?(nx,ny,rev,$game_player)
        queue << q
        pre[q]=[at,dir]
      end
    end
    need(pre.key?(home),"no dry native local path from #{start} to #{home}")
    steps=[]
    while pre[home]
      home,d=pre.fetch(home)
      steps << d
    end
    steps.reverse
  end

  def self.walk(x,y)
    mid=$game_map.map_id
    dry_path([x,y]).each { |d| drive(d) }
    need(pos==[mid,x,y],"wrong scratch route anchor")
  end

  def self.verify_visible_and_terrain
    m=$game_map
    need(Graphics.width>0 && Graphics.height>0 && $scene.respond_to?(:updateSpritesets),
         "native renderer not initialized")
    tags=[]
    m.height.times do |y|
      m.width.times do |x|
        if m.terrain_tag(x,y).id == :TallGrass
          need(m.bush?(x,y) && m.deepBush?(x,y),"native TallGrass lost bush role")
          tags << [x,y]
        end
      end
    end
    tags
  end

  def self.run
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    phase=ENV.fetch("BLUE_GALAR_L_MODE")
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") &&
         File.dirname(@saves).casecmp?(@profile) && Dir.empty?(@saves) &&
         token.match?(/\A[0-9a-f]{24}\z/),"not the isolated native QA profile")
    if phase=="compile"
      need(PEERS.none? { |id| File.exist?("Data/Map#{id}.rxdata") },"peer overlay mounted before fresh compiler")
      File.binwrite(File.join(@profile,"compiled.json"),
                    "{\"nonce\":\"#{token}\",\"mode\":\"compile\",\"no_peer_maps\":true}\n")
      return
    end
    need(phase=="walk","wrong proof phase")
    idx=load_data("Data/MapInfos.rxdata")
    tilesets=load_data("Data/Tilesets.rxdata")
    maps_ok=PEERS.all? do |id|
      m=load_data("Data/Map#{id}.rxdata")
      idx.key?(id) && tilesets[m.tileset_id].tileset_name=="QA_Galar_Peer_#{id}" &&
        m.events.empty? && m.encounter_list.empty?
    end
    need(maps_ok,"wrong native authored role or active event")
    need([7001,7022,7023].none?{|m|idx.key?(m)},"Wedgehurst or Weald unexpectedly mounted")
    intended=[7000,"N",32,7011,"S",14]
    graph=load_data("Data/map_connections.dat")
    need(graph.select{|x| PEERS.include?(x[0]) || PEERS.include?(x[3])}==[intended],"production graph contaminated")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    SaveData.initialize_bootup_values
    $DEBUG=false
    Game.start_new
    $game_system.encounter_disabled=true
    MapFactoryHelper.clear
    need(MapFactoryHelper.mapsConnected?(7000,7011) && MapFactoryHelper.mapsConnected?(7011,7000) &&
         !MapFactoryHelper.mapsConnected?(7011,7001) && !MapFactoryHelper.mapsConnected?(7000,7022),
         "native compiler graph outside the paired closure")
    $map_factory.setup(7000)
    $game_player.moveto(42,16) # Only the explicit initial disposable yard seed.
    @factory=$map_factory
    @moves=@blocked=0
    @crossings=[]
    @callbacks=[]
    EventHandlers.add(:on_leave_map,:g01l_record_depart,
      proc { |to,_| @callbacks << [:leave,$game_map.map_id,to,$game_player.x,$game_player.y] })
    EventHandlers.add(:on_enter_map,:g01l_record_arrive,
      proc { |old| @callbacks << [:enter,old,$game_map.map_id,$game_player.x,$game_player.y] })
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    frame0=Graphics.frame_count
    need(pos==[7000,42,16] && idle? && verify_visible_and_terrain.empty?,"not the intended fresh arrival")

    trace("Native dry opening: walk from Hop yard to the paired cap")
    walk(32,0)
    drive(8,[7011,14,25])
    grass=verify_visible_and_terrain
    need(grass.size==42 && grass.all?{|x,y|x>=16 && x<=27 && y>=6 && y<=21},"native grass placement differs")
    walk(17,1)
    outbound=@moves
    need(outbound==56,"unexpected outbound dry length #{outbound}")
    trace("Unbuilt Wedgehurst cap stays sealed in Game.exe")
    drive(8,[7011,17,0]); drive(8,nil,true); drive(2,[7011,17,1])
    leg=@moves
    trace("Walk south through the same physical cap and back to the yard")
    walk(14,25)
    drive(2,[7000,32,0])
    walk(42,16)
    inbound=@moves-leg
    need(inbound==56 && @crossings==[[7000,7011,14,25],[7011,7000,32,0]],"native round trip differs")
    trace("Postwick west frontier to Weald remains sealed in Game.exe")
    walk(1,30)
    drive(4,nil,true)
    walk(42,16)
    need(@callbacks==[[:leave,7000,7011,32,-1],[:enter,7000,7011,14,25],
                      [:leave,7011,7000,14,26],[:enter,7011,7000,32,0]],"native callback ordering/coords changed")
    need(@blocked==2 && idle? && Dir.empty?(@saves),"frontier or no-save assumption violated")
    frames=Graphics.frame_count-frame0
    need(frames>0,"Game.exe frames did not advance")
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    # Basic typed JSON avoids depending on a Ruby stdlib JSON package from the game.
    File.binwrite(File.join(@profile,"walking.json"),
      "{\"nonce\":\"#{token}\",\"mode\":\"walk\",\"marker\":\"#{MARKER}\"," +
      "\"crossings\":[[7000,7011,14,25],[7011,7000,32,0]],\"steps\":#{outbound+inbound}," +
      "\"blocked_frontier_checks\":#{@blocked},\"grass_cells\":#{grass.size},\"native_frames\":#{frames},\"profile_saves\":0}\n")
  end
end
