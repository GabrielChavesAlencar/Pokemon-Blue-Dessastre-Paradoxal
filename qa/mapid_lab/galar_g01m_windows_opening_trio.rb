# Extends the exact successful Game.exe observer only in throwaway scratch.
module BlueGalarG01LWindows
  TRIO=[7000,7011,7001].freeze
  TRIO_MARKER="MAPID_GALAR_G01M_WINDOWS_GAME_EXE_OPENING_TRIO_OK".freeze
  class << self
    alias g01l_untouched_compile run
  end

  def self.run
    return g01l_untouched_compile if ENV.fetch("BLUE_GALAR_L_MODE")=="compile"
    need(ENV.fetch("BLUE_GALAR_L_MODE")=="walk","unrecognized three-map native mode")
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") &&
         File.dirname(@saves).casecmp?(@profile) && Dir.empty?(@saves) &&
         token.match?(/\A[0-9a-f]{24}\z/),"not a new isolated three-map profile")
    catalog=load_data("Data/MapInfos.rxdata")
    roles=load_data("Data/Tilesets.rxdata")
    owned=TRIO.all? do |mid|
      m=load_data("Data/Map#{mid}.rxdata")
      catalog.key?(mid) && roles[m.tileset_id].tileset_name=="QA_Galar_Peer_#{mid}" &&
        m.events.empty? && m.encounter_list.empty?
    end
    need(owned && [7012,7022,7023,7024].none?{|x|catalog.key?(x)},"research lab/Weald/Route 2 improperly activated")
    conns=load_data("Data/map_connections.dat")
    local=conns.select{|c| c.values_at(0,3).any?{|mid|TRIO.include?(mid)}}
    need(local==[[7000,"N",32,7011,"S",14],[7011,"N",17,7001,"S",16]],"native MapConnections contaminated")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    SaveData.initialize_bootup_values
    $DEBUG=false
    Game.start_new
    $game_system.encounter_disabled=true
    MapFactoryHelper.clear
    need(MapFactoryHelper.mapsConnected?(7000,7011) && MapFactoryHelper.mapsConnected?(7011,7001) &&
         !MapFactoryHelper.mapsConnected?(7001,7012) && !MapFactoryHelper.mapsConnected?(7000,7022),
         "staged continuous seams or sealed frontiers differ")
    $map_factory.setup(7000)
    $game_player.moveto(42,16)  # Explicit initial yard seed only; no later warp.
    @factory=$map_factory
    @moves=@blocked=0
    @crossings=[]
    physical=[]
    EventHandlers.add(:on_leave_map,:g01m_trio_depart,
      proc { |dst,_map| physical<<[:leave,$game_map.map_id,dst,$game_player.x,$game_player.y] })
    EventHandlers.add(:on_enter_map,:g01m_trio_arrive,
      proc { |old| physical<<[:arrive,old,$game_map.map_id,$game_player.x,$game_player.y] })
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    first_frame=Graphics.frame_count
    need(pos==[7000,42,16] && idle? && verify_visible_and_terrain.empty? && $player.party.empty?,
         "not fresh pre-starter yard state")
    need(!$game_player.passable?(1,30,4),"initial Weald frontage not sealed")
    trace("Drive both real border inputs to Wedgehurst, with no starter")
    walk(32,0)
    drive(8,[7011,14,25])
    grass=verify_visible_and_terrain
    need(grass.size==42,"exact native Route 1 grass role lost")
    walk(17,0)
    drive(8,[7001,16,46])
    need(verify_visible_and_terrain.empty?,"Wedgehurst must not inherit R01 wild-grass tags")
    walk(14,42)
    need(pos==[7001,14,42] && $player.party.empty?,"native Station frontage arrival was not pre-starter")
    go=@moves
    need(go==64,"dry outward direction differs: #{go}")
    trace("Station facade is not an active event and east Route 2 stays sealed")
    drive(8,[7001,14,41])
    drive(8,nil,true)
    $game_player.turn_generic(8)
    need(!$game_player.check_event_trigger_there([0]) && idle?,"unexpected Station Action event")
    drive(2,[7001,14,42])
    walk(54,5)
    drive(6,nil,true)
    walk(14,42)
    section=@moves
    # The full dry scratch session must stay below project's 300-step autosave.
    need(section+64<300,"unexpected test path may reach autosave threshold")
    trace("Return through Wedgehurst south and Route 1 south at native standing points")
    walk(16,46)
    drive(2,[7011,17,0])
    walk(14,25)
    drive(2,[7000,32,0])
    walk(42,16)
    back=@moves-section
    need(back==64 && @blocked==2 && $player.party.empty? && Dir.empty?(@saves),"native return, blocked input, party or save differed")
    need(@crossings==[[7000,7011,14,25],[7011,7001,16,46],[7001,7011,17,0],[7011,7000,32,0]],
         "incorrect native map order or arrival")
    need(physical==[[:leave,7000,7011,32,-1],[:arrive,7000,7011,14,25],
                    [:leave,7011,7001,17,-1],[:arrive,7011,7001,16,46],
                    [:leave,7001,7011,16,47],[:arrive,7001,7011,17,0],
                    [:leave,7011,7000,14,26],[:arrive,7011,7000,32,0]],"wrong native physical callback order")
    frames=Graphics.frame_count-first_frame
    need(frames>0 && idle?,"actual Scene_Map frames did not advance")
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    File.binwrite(File.join(@profile,"three-walking.json"),
      "{\"nonce\":\"#{token}\",\"mode\":\"walk\",\"marker\":\"#{TRIO_MARKER}\"," +
      "\"crossings\":[[7000,7011,14,25],[7011,7001,16,46],[7001,7011,17,0],[7011,7000,32,0]]," +
      "\"steps\":#{go+back},\"grass_cells\":#{grass.size},\"station_stand\":[14,42]," +
      "\"native_frames\":#{frames},\"blocked_frontiers\":#{@blocked},\"profile_saves\":0}\n")
  end
end
