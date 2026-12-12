# Isolated Galar house New Game and reciprocal native Action doors.
module BlueGalarG01O
  MARKER="MAPID_GALAR_G01O_NATIVE_HOME_NEW_GAME_AND_DOORS_OK".freeze
  IN=[0,7021,14,12,8,0].freeze
  OUT=[0,7000,9,18,2,0].freeze
  START=[7021,7,7].freeze
  class << self
    attr_accessor :pressed,:starts,:menu_enabled,:checkpoint_dir
  end
  def self.checkpoint(stage)
    File.open(File.join(checkpoint_dir,"home-checkpoints.txt"),"ab"){|f| f.write(stage+"\n")}
  end
  module InputTap
    def trigger?(key,*args)
      if BlueGalarG01O.menu_enabled && key==Input::USE && caller_locations(1,1).first.base_label=="pbChoose"
        BlueGalarG01O.menu_enabled=false
        BlueGalarG01O.pressed+=1
        BlueGalarG01O.checkpoint("title-selected-native-USE")
        return true
      end
      super
    end
  end
  module TitleTap
    def pbStartScene(*args)
      BlueGalarG01O.checkpoint("title-panels-enter")
      super
    end
    def pbStartScene2
      BlueGalarG01O.checkpoint("title-fade-enter")
      super
    end
    def pbChoose(commands,continue_idx)
      BlueGalarG01O.checkpoint("title-chooser-enter")
      n=commands.index(_INTL("New Game"))
      raise "stock empty title not on New Game" unless n==0 && continue_idx==-1 &&
             @sprites["cmdwindow"].index==n && BlueGalarG01O.pressed==0
      BlueGalarG01O.menu_enabled=true
      v=super
      raise "stock title did not select New Game" unless v==n && BlueGalarG01O.pressed==1
      v
    ensure
      BlueGalarG01O.menu_enabled=false
    end
  end
  module NoSaves
    def save(*)
      raise "G01O cannot save"
    end
    def load(*)
      raise "G01O cannot load"
    end
    def start_new(*)
      raise "New Game must be selected exactly once" unless BlueGalarG01O.starts==0 && BlueGalarG01O.pressed==1
      BlueGalarG01O.starts+=1
      BlueGalarG01O.checkpoint("native-start-new-enter")
      r=super
      BlueGalarG01O.checkpoint("native-start-new-return")
      r
    end
  end
end
module BlueGalarG01LWindows
  class << self
    alias g01l_plain_compile run
  end
  def self.make_action(raw,name,x,y,destination)
    need(raw.events.empty?,"refusing to overwrite any native events")
    e=RPG::Event.new(x,y)
    e.id=1
    e.name=name
    page=e.pages.fetch(0)
    page.trigger=0
    page.through=false
    # These invisible local triggers occupy visibly closed thresholds.
    page.graphic.character_name=""
    page.list=[RPG::EventCommand.new(201,0,destination.dup),RPG::EventCommand.new(0,0,[])]
    raw.events[e.id]=e
  end
  def self.door_action(direction,coords,command,landing)
    BlueGalarG01O.checkpoint("threshold-#{pos.join('-')}-before-action")
    event=$game_map.events.fetch(1)
    now=pos
    dx,dy,_=VECS.fetch(direction)
    need([event.x,event.y]==coords && [now[1]+dx,now[2]+dy]==coords &&
         !event.starting && !event.over_trigger? && event.trigger==0 &&
         !$game_player.passable?(now[1],now[2],direction),"native door is not a blocked Action threshold")
    need(event.list.map(&:code)==[201,0] && event.list[0].parameters==command,"native door destination/lists differ")
    $game_player.turn_generic(direction)
    need($game_player.check_event_trigger_there([0]) && event.starting,"native player Action did not identify the intended door")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id)==1,"wrong event interpreter selected")
    deadline=System.uptime+8
    while i.running? && !$game_temp.player_transferring
      Graphics.update
      Input.update
      i.update
      need(System.uptime<deadline,"native event transfer timed out")
    end
    need($game_temp.player_transferring,"native interpretration did not request a real transfer")
    BlueGalarG01O.checkpoint("threshold-#{pos.join('-')}-engine-transfer")
    $scene.transfer_player
    BlueGalarG01O.checkpoint("threshold-#{pos.join('-')}-new-map")
    i.update while i.running? && System.uptime<deadline
    need(idle? && pos==landing && $game_player.direction==command[4],"unexpected receiver after Action")
    @door_transfers << [now[0],*pos]
  end
  def self.native_colors
    v=Graphics.snap_to_bitmap
    colors={}
    10.times do |y|
      12.times do |x|
        p=v.get_pixel((x+1)*v.width/13,(y+1)*v.height/11)
        colors[[p.red.to_i,p.green.to_i,p.blue.to_i]]=true
      end
    end
    need(colors.size>4,"the authored home did not render visible colors")
    colors.size
  ensure
    v.dispose if v
  end
  def self.run
    m=ENV.fetch("BLUE_GALAR_L_MODE")
    return g01l_plain_compile if m=="compile"
    need(m=="home","unknown native phase")
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         Dir.empty?(@saves) && token.match?(/\A[0-9a-f]{24}\z/),"not an empty isolated Game.exe profile")
    BlueGalarG01O.checkpoint_dir=@profile
    BlueGalarG01O.checkpoint("native-entry")
    data="Data/System.rxdata"
    town_path="Data/Map7000.rxdata"
    inside_path="Data/Map7021.rxdata"
    originals=[data,town_path,inside_path].to_h { |f| [f,File.binread(f)] }
    town=load_data(town_path)
    inside=load_data(inside_path)
    maps=load_data("Data/MapInfos.rxdata")
    roles=load_data("Data/Tilesets.rxdata")
    need([7000,7011,7001,7021].all?{|x|maps.key?(x)} && [7012,7022,7023,7024].none?{|x|maps.key?(x)} &&
         [inside.width,inside.height]==[39,14] && roles[inside.tileset_id].tileset_name=="QA_Galar_Home_7021",
         "wrong four-map candidate at New Game")
    need((roles[town.tileset_id].passages[town.data[9,17,0]]&15)==15 &&
         (roles[town.tileset_id].passages[town.data[9,18,0]]&15)!=15 &&
         (roles[inside.tileset_id].passages[inside.data[14,13,0]]&15)==15,
         "authored home threshold is not a solid cell at a dry approach")
    make_action(town,"Postwick: porta da casa",9,17,BlueGalarG01O::IN)
    make_action(inside,"Casa de Postwick: saida sul",14,13,BlueGalarG01O::OUT)
    need(load_data("Data/map_connections.dat").none?{|row|row.values_at(0,3).include?(7021)},
         "home must not be a map seam")
    begin
      save_data(town,town_path)
      save_data(inside,inside_path)
      s=load_data(data)
      s.start_map_id,s.start_x,s.start_y=*BlueGalarG01O::START
      save_data(s,data)
      $data_system=s
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,@saves.freeze)
      $DEBUG=false
      MapFactoryHelper.clear
      need(Settings::LANGUAGES.length<=1,"stock language selection is interactive")
      BlueGalarG01O.checkpoint("native-boot-settings-enter")
      Game.set_up_system
      BlueGalarG01O.checkpoint("native-boot-settings-return")
      Graphics.update
      Game.singleton_class.prepend(BlueGalarG01O::NoSaves)
      Input.singleton_class.prepend(BlueGalarG01O::InputTap)
      PokemonLoad_Scene.prepend(BlueGalarG01O::TitleTap)
      BlueGalarG01O.pressed=BlueGalarG01O.starts=0
      trace("Open native title, choose ordinary New Game into the isolated System home start")
      BlueGalarG01O.checkpoint("stock-title-entry")
      PokemonLoadScreen.new(PokemonLoad_Scene.new).pbStartLoadScreen
      BlueGalarG01O.checkpoint("stock-title-return")
      need(BlueGalarG01O.starts==1 && BlueGalarG01O.pressed==1 && pos==BlueGalarG01O::START &&
           $scene.is_a?(Scene_Map) && $player.party.empty?,"native New Game did not open inside the authored home")
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @door_transfers=[]
      # The branch contains no live encounters yet; do not toggle storyline flags.
      frame=Graphics.frame_count
      BlueGalarG01O.checkpoint("home-render-entry")
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      colors=native_colors
      BlueGalarG01O.checkpoint("home-visible")
      trace("Walk indoors through living, entrance, kitchen and bedroom; use south exit then return")
      [[14,8],[24,7],[32,8],[14,12]].each do |x,y|
        walk(x,y)
        BlueGalarG01O.checkpoint("home-arrival-#{x}-#{y}")
      end
      house_steps=@moves
      drive(2,nil,true)
      door_action(2,[14,13],BlueGalarG01O::OUT,[7000,9,18])
      drive(8,nil,true)
      door_action(8,[9,17],BlueGalarG01O::IN,[7021,14,12])
      door_action(2,[14,13],BlueGalarG01O::OUT,[7000,9,18])
      trace("Travel through the pre-starter approved dry road to the Station frontage")
      BlueGalarG01O.checkpoint("first-station-path-start")
      walk(32,0)
      drive(8,[7011,14,25])
      BlueGalarG01O.checkpoint("first-route-seam")
      need(verify_visible_and_terrain.size==42,"Route 1 grass role changed")
      walk(17,0)
      drive(8,[7001,16,46])
      BlueGalarG01O.checkpoint("second-route-seam")
      walk(14,42)
      need(pos==[7001,14,42] && $player.party.empty? && Dir.empty?(@saves) && @blocked==2 &&
           @crossings==[[7000,7011,14,25],[7011,7001,16,46]] &&
           @door_transfers==[[7021,7000,9,18],[7000,7021,14,12],[7021,7000,9,18]],
           "first dry station arrival, home sequence or no-save condition differs")
      frames=Graphics.frame_count-frame
      need(house_steps>0 && frames>0,"native movement/renderer inactive")
      File.binwrite(File.join(@profile,"home.json"),
        "{\"mode\":\"home\",\"nonce\":\"#{token}\",\"marker\":\"#{BlueGalarG01O::MARKER}\","+
        "\"title_new_game\":1,\"start\":[7021,7,7],\"station_stand\":[7001,14,42],"+
        "\"house_steps\":#{house_steps},\"steps\":#{@moves},\"actions\":3,\"grass_cells\":42,"+
        "\"native_frames\":#{frames},\"home_visible_colors\":#{colors},\"personal_saves\":0}\n")
    ensure
      originals.each{|p,b|File.binwrite(p,b)}
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
