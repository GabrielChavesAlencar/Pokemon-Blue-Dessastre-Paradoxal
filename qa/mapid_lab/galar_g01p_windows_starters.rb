# Isolated Galar house New Game and reciprocal native Action doors.
module BlueGalarG01P
  MARKER="MAPID_GALAR_G01P_NATIVE_LEON_AND_STARTER_OK".freeze
  IN=[0,7021,14,12,8,0].freeze
  OUT=[0,7000,9,18,2,0].freeze
  START=[7021,7,7].freeze
  class << self
    attr_accessor :pressed,:starts,:checkpoint_dir,:result,:selection,:window,:window_update,:shifted,:uses,:down_moves,:armed_at
  end
  def self.checkpoint(stage)
    File.open(File.join(checkpoint_dir,"home-checkpoints.txt"),"ab"){|f| f.write(stage+"\n")}
  end
  LEON="NPC_SWSH_Leon".freeze
  STATION={map:7001,id:2,xy:[14,41],approach:[14,42],direction:8}.freeze
  YARD={map:7000,id:2,xy:[42,15],approach:[42,16],direction:8}.freeze
  CANDIDATES={ "starter_grookey"=>:GROOKEY,"starter_scorbunny"=>:SCORBUNNY,
               "starter_sobble"=>:SOBBLE }.freeze

  def self.capture(v)
    raise "more than one result from the same native NPC" unless result.nil?
    self.result=v
  end

  def self.poll_deadline
    raise "native starter dialogue timed out" if selection && !selection.empty? && System.uptime-armed_at>24
  end

  def self.menu_for(indices)
    self.selection=indices.dup
    self.window=nil
    self.armed_at=System.uptime
  end

  def self.commands
    first=selection&.first
    if first && first[0]==:choose
      BlueGalarApprovedOpening::MOVES.keys.map{|s|GameData::Species.get(s).name}+[_INTL("Agora não")]
    elsif first && first[0]==:confirm
      [_INTL("Yes"),_INTL("No")]
    end
  end

  # The harness never assigns index or returns a fake menu answer. It moves the
  # observed native window using DOWN then emits USE only when at that index.
  module WindowTap
    def update
      p=BlueGalarG01P
      return super unless p.selection && !p.selection.empty? && commands==p.commands
      p.window=self
      p.window_update=true
      p.shifted=false
      super
    ensure
      p.window_update=false if p && p.window.equal?(self)
    end
  end
  module InputTap
    def update(*args)
      BlueGalarG01P.poll_deadline
      super
    end
    def repeat?(key,*args)
      p=BlueGalarG01P
      if p.window_update && key==Input::DOWN && p.selection&.first &&
         p.window.index<p.selection.first[1] && !p.shifted
        p.shifted=true
        p.down_moves+=1
        return true
      end
      super
    end
    def trigger?(key,*args)
      p=BlueGalarG01P
      if key==Input::USE && p.selection&.first && p.window &&
         caller_locations(1,1).first.base_label=="pbShowCommands" &&
         p.window.index==p.selection.first[1]
        p.uses<<p.selection.shift
        p.window=nil
        return true
      end
      super
    end
  end
  module NoSaves
    def save(*)
      raise "G01P cannot save"
    end
    def load(*)
      raise "G01P cannot load"
    end
    def start_new(*)
      raise "Direct isolated native System start may run just once" unless BlueGalarG01P.starts==0 && BlueGalarG01P.pressed==0
      BlueGalarG01P.starts+=1
      BlueGalarG01P.checkpoint("native-start-new-enter")
      r=super
      BlueGalarG01P.checkpoint("native-start-new-return")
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
    BlueGalarG01P.checkpoint("threshold-#{pos.join('-')}-before-action")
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
    BlueGalarG01P.checkpoint("threshold-#{pos.join('-')}-engine-transfer")
    $scene.transfer_player
    BlueGalarG01P.checkpoint("threshold-#{pos.join('-')}-new-map")
    i.update while i.running? && System.uptime<deadline
    need(idle? && pos==landing && $game_player.direction==command[4],"unexpected receiver after Action")
    @door_transfers << [now[0],*pos]
  end
  def self.add_leon(raw,label,binding)
    e=RPG::Event.new(*binding[:xy])
    e.id=binding[:id]
    e.name=BlueGalarApprovedOpening::ACTOR_NAMES.fetch(label)
    need(!raw.events.key?(e.id),"Leon would overwrite a native event")
    page=e.pages.fetch(0)
    page.trigger=0
    page.through=false
    page.graphic.character_name=BlueGalarG01P::LEON
    page.graphic.direction=2
    script=if label==:meeting
      'result=BlueGalarApprovedOpening.meet_leon!(self); '+
      'pbMessage(_INTL("Leon: Vamos voltar para Postwick. Quero apresentar três parceiros." )+92.chr+"wtnp[10]") if result; '+
      'BlueGalarG01P.capture(result)'
    else
      'BlueGalarG01P.capture(BlueGalarApprovedOpening.offer_starter!(self))'
    end
    page.list=[RPG::EventCommand.new(355,0,[script]),RPG::EventCommand.new(0,0,[])]
    raw.events[e.id]=e
  end
  def self.actor_action(label,binding)
    p=BlueGalarG01P
    e=$game_map.events.fetch(binding[:id])
    need(pos==[binding[:map],*binding[:approach]] &&
         e.name==BlueGalarApprovedOpening::ACTOR_NAMES.fetch(label) &&
         [e.x,e.y]==binding[:xy] && e.character_name==p::LEON &&
         e.trigger==0 && !e.over_trigger? && !e.starting &&
         e.list.map(&:code)==[355,0] && idle?,"native authentic Leon contact changed")
    p.result=nil
    $game_player.turn_generic(binding[:direction])
    need($game_player.check_event_trigger_there([0]) && e.starting,"native Action missed Leon")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(e),"the engine chose the wrong Leon Event")
    deadline=System.uptime+50
    until !i.running?
      need(System.uptime<deadline,"native Action interpreter timed out")
      Graphics.update
      Input.update
      i.update
    end
    need(idle? && pos==[binding[:map],*binding[:approach]] && !p.result.nil?,"native Action moved the player or gave no result")
    p.result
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
    wanted=BlueGalarG01P::CANDIDATES.fetch(m)
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         Dir.empty?(@saves) && token.match?(/\A[0-9a-f]{24}\z/),"not an empty isolated Game.exe profile")
    BlueGalarG01P.checkpoint_dir=@profile
    BlueGalarG01P.checkpoint("native-entry")
    data="Data/System.rxdata"
    town_path="Data/Map7000.rxdata"
    inside_path="Data/Map7021.rxdata"
    station_path="Data/Map7001.rxdata"
    originals=[data,town_path,inside_path,station_path].to_h { |f| [f,File.binread(f)] }
    town=load_data(town_path)
    inside=load_data(inside_path)
    station=load_data(station_path)
    maps=load_data("Data/MapInfos.rxdata")
    roles=load_data("Data/Tilesets.rxdata")
    need([7000,7011,7001,7021].all?{|x|maps.key?(x)} && [7012,7022,7023,7024].none?{|x|maps.key?(x)} &&
         [inside.width,inside.height]==[39,14] && roles[inside.tileset_id].tileset_name=="QA_Galar_Home_7021",
         "wrong four-map candidate at New Game")
    need((roles[town.tileset_id].passages[town.data[9,17,0]]&15)==15 &&
         (roles[town.tileset_id].passages[town.data[9,18,0]]&15)!=15 &&
         (roles[inside.tileset_id].passages[inside.data[14,13,0]]&15)==15,
         "authored home threshold is not a solid cell at a dry approach")
    make_action(town,"Postwick: porta da casa",9,17,BlueGalarG01P::IN)
    make_action(inside,"Casa de Postwick: saida sul",14,13,BlueGalarG01P::OUT)
    add_leon(station,:meeting,BlueGalarG01P::STATION)
    add_leon(town,:yard,BlueGalarG01P::YARD)
    need(load_data("Data/map_connections.dat").none?{|row|row.values_at(0,3).include?(7021)},
         "home must not be a map seam")
    begin
      save_data(town,town_path)
      save_data(inside,inside_path)
      save_data(station,station_path)
      s=load_data(data)
      s.start_map_id,s.start_x,s.start_y=*BlueGalarG01P::START
      save_data(s,data)
      $data_system=s
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,@saves.freeze)
      $DEBUG=false
      MapFactoryHelper.clear
      need(Settings::LANGUAGES.length<=1,"stock language selection is interactive")
      BlueGalarG01P.checkpoint("native-boot-settings-enter")
      Game.set_up_system
      BlueGalarG01P.checkpoint("native-boot-settings-return")
      Graphics.update
      Game.singleton_class.prepend(BlueGalarG01P::NoSaves)
      BlueGalarG01P.pressed=BlueGalarG01P.starts=0
      trace("Run real Game.start_new on isolated System start; native title handoff not claimed")
      BlueGalarG01P.checkpoint("direct-qa-system-start")
      Game.start_new
      need(BlueGalarG01P.starts==1 && BlueGalarG01P.pressed==0 && pos==BlueGalarG01P::START &&
           $scene.is_a?(Scene_Map) && $player.party.empty?,"native System start did not open inside the authored home")
      g=BlueGalarApprovedOpening
      p=BlueGalarG01P
      g.attach!(meeting:p::STATION,yard:p::YARD)
      need(g.start_prologue! && g.phase==:opening,"native start did not initialize clean prologue state")
      p.selection=nil
      p.uses=[]
      p.down_moves=0
      Input.singleton_class.prepend(p::InputTap)
      Window_CommandPokemonEx.prepend(p::WindowTap)
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @door_transfers=[]
      # The branch contains no live encounters yet; do not toggle storyline flags.
      frame=Graphics.frame_count
      BlueGalarG01P.checkpoint("home-render-entry")
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      colors=native_colors
      walk(14,12)
      door_action(2,[14,13],p::OUT,[7000,9,18])
      walk(42,16)
      need(actor_action(:yard,p::YARD)==:not_ready && $player.party.empty? && g.starter_receipt.nil? &&
           g.phase==:opening,"starter incorrectly granted before first station meeting")
      p.checkpoint("first-yard-rejected")
      walk(32,0)
      drive(8,[7011,14,25])
      need(g.phase==:outbound && verify_visible_and_terrain.size==42,"first dry route didn't create correct opening phase")
      walk(17,0)
      drive(8,[7001,16,46])
      walk(14,42)
      need(g.phase==:at_station && $player.party.empty? && actor_action(:meeting,p::STATION).equal?(true) &&
           g.phase==:met_leon && g.starter_receipt.nil? && $player.party.empty?,"station Leon did not unlock only the return")
      need(actor_action(:meeting,p::STATION).equal?(false) && $player.party.empty?,"station repeat touched party")
      p.checkpoint("met-authentic-leon-station")
      walk(16,46)
      drive(2,[7011,17,0])
      need(g.phase==:inbound,"first return seam not recognized")
      walk(14,25)
      drive(2,[7000,32,0])
      walk(42,16)
      need(g.phase==:at_yard && $player.party.empty?,"second return seam or dry yard custody differs")
      p.menu_for([[:choose,3]])
      need(actor_action(:yard,p::YARD)==:declined && p.selection.empty? && g.phase==:at_yard &&
           $player.party.empty? && g.starter_receipt.nil?,"native menu decline granted something")
      p.checkpoint("native-decline-from-menu")
      pick=g::MOVES.keys.index(wanted)
      expected_inputs=[[:choose,3],[:choose,pick],[:confirm,0]]
      p.menu_for([[:choose,pick],[:confirm,0]])
      need(actor_action(:yard,p::YARD)==:granted && p.selection.empty? && p.uses==expected_inputs &&
           p.down_moves==3+pick,"native menu/confirmation or starter grant did not complete")
      p.checkpoint("native-menu-confirmed")
      party=$player.party
      saved=g.starter_receipt
      new_mon=party.first
      expected=g::MOVES.fetch(wanted)
      need(party.size==1 && new_mon.species==wanted && new_mon.level==5 && new_mon.moves.map(&:id)==expected &&
           new_mon.owner.id==$player.id && saved[:owner_id]==$player.id && saved[:species]==wanted &&
           saved[:personal_id]==new_mon.personalID && g.starter_in_current_party? &&
           actor_action(:yard,p::YARD)==:already_granted && $player.party.equal?(party) &&
           party.size==1 && party.first.equal?(new_mon) && g.starter_receipt==saved && p.uses==expected_inputs,
           "starter receipt, true party mutation or same slot duplicate refusal differs")
      frames=Graphics.frame_count-frame
      need(@door_transfers==[[7021,7000,9,18]] &&
           @crossings==[[7000,7011,14,25],[7011,7001,16,46],[7001,7011,17,0],[7011,7000,32,0]] &&
           frames>0 && Dir.empty?(@saves),"unexpected itinerary or save")
      step_marker=BlueGalarG01P::MARKER
      json_moves=expected.map{|mv|"\"#{mv}\""}.join(",")
      File.binwrite(File.join(@profile,"starter.json"),
        "{\"mode\":\"#{m}\",\"nonce\":\"#{token}\",\"marker\":\"#{step_marker}\","+
        "\"species\":\"#{wanted}\",\"level\":5,\"moves\":[#{json_moves}],\"party_size\":1,"+
        "\"real_menu_uses\":#{p.uses.size},\"native_cursor_down\":#{p.down_moves},\"physical_moves\":#{@moves},"+
        "\"native_frames\":#{frames},\"native_pending_title\":true,\"created_saves\":0,\"actual_party_owner_match\":true,"+
        "\"refused_early\":true,\"refused_duplicate\":true,\"declined_then_granted\":true,\"same_player_individual\":true}\n")
    ensure
      originals.each{|p,b|File.binwrite(p,b)}
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
