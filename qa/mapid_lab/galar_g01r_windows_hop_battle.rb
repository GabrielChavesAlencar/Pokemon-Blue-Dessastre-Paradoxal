# Native probe of the installed shared title and the Galar-only readiness gate.
module BlueGalarTitleWitness
  MARKER="MAPID_GALAR_G01Q_NATIVE_SHARED_TITLE_GALAR_OK".freeze
  NOTICE="Galar ainda não tem a abertura verificada nesta instalação. Nenhum save foi alterado.".freeze
  PLANS={
    "title_cancel"=>["new","cancel","quit"].freeze,
    "title_unavailable"=>["new","unavailable","cancel","quit"].freeze,
    "title_galar"=>["new","galar"].freeze
  }.freeze
  class << self
    attr_accessor :mode,:remaining,:inputs,:window,:window_update,:shifted,:notice,:notice_inputs,
                  :notice_closed,:starts,:router,:deadline,:profile,:frame_base,:title_frames
  end
  def self.mark(x)
    File.open(File.join(profile,"title-checkpoints.txt"),"ab"){|f|f.write(x+"\n")}
  end
  def self.target(commands)
    expected = remaining&.first
    return nil unless expected
    outer=commands.include?(_INTL("New Game")) && commands.include?(_INTL("Quit Game"))
    inner=commands.include?(_INTL("Decades")) && commands.include?(_INTL("Voltar ao menu"))
    label = case expected
            when "new" then outer && "New Game"
            when "quit" then outer && "Quit Game"
            when "cancel" then inner && "Voltar ao menu"
            when "unavailable" then inner && "Galar (indisponível)"
            when "galar" then inner && "Galar"
            end
    label ? commands.index(_INTL(label)) : nil
  end

  module WindowTap
    def update
      q=BlueGalarTitleWitness
      return super if q.target(commands).nil?
      q.window=self
      q.window_update=true
      q.shifted=false
      super
    ensure
      q.window_update=false if q && q.window.equal?(self)
    end
  end
  module InputTap
    def update(*args)
      q=BlueGalarTitleWitness
      raise "native shared title interaction timed out" if q.remaining && System.uptime>q.deadline
      super
    end
    def repeat?(key,*args)
      q=BlueGalarTitleWitness
      if q.window_update && q.window && !q.shifted
        target=q.target(q.window.commands)
        if target && ((key==Input::DOWN && q.window.index<target) ||
                      (key==Input::UP && q.window.index>target))
          q.shifted=true
          return true
        end
      end
      super
    end
    def trigger?(key,*args)
      q=BlueGalarTitleWitness
      if key==Input::USE
        caller_name=caller_locations(1,1).first.base_label
        if q.window && !q.notice
          target=q.target(q.window.commands)
          if target && q.window.index==target &&
             (q.remaining.first=="new" || q.remaining.first=="quit" ? caller_name=="pbChoose" :
                                                                       caller_name=="pbShowCommands")
            v=q.remaining.shift
            q.inputs<<v
            q.mark("real-cursor-use-"+v)
            q.window=nil
            return true
          end
        elsif q.notice && caller_name=="pbMessageDisplay" &&
              System.uptime-q.notice_inputs.last.to_f>0.22
          q.notice_inputs<<System.uptime
          return true
        end
      end
      super
    end
  end
  module RouterTap
    def choose_start_region(*args)
      q=BlueGalarTitleWitness
      q.mark("live-BlueKantoTitle-router-enter")
      result=super
      q.router<<result
      q.mark("live-BlueKantoTitle-router-return-#{result}")
      result
    end
  end
  module ChooserTap
    def pbChoose(*args)
      BlueGalarTitleWitness.mark("live-stock-title-chooser-enter")
      result=super
      BlueGalarTitleWitness.mark("live-stock-title-chooser-return-#{result}")
      result
    end
  end
  module MessageTap
    def pbMessage(message,*args,&block)
      q=BlueGalarTitleWitness
      return super unless q.mode=="title_unavailable" && message==_INTL(q::NOTICE)
      q.notice=true
      q.mark("native-unavailable-notice-enter")
      result=super
      q.notice_closed=true
      q.mark("native-unavailable-notice-return")
      result
    ensure
      q.notice=false if q && message==_INTL(q::NOTICE)
    end
  end
  module GameTap
    def save(*)
      raise "shared title test forbids all saves"
    end
    def load(*)
      raise "empty shared title test cannot load"
    end
    def start_new(*)
      q=BlueGalarTitleWitness
      raise "unexpected New Game/fallback" unless q.mode=="title_galar" && q.remaining.empty? &&
        q.inputs==["new","galar"] && q.router==[:integrated] && q.starts==0 &&
        BlueRegionStart.instance_variable_get(:@requested_initial)=="GALAR"
      q.title_frames=Graphics.frame_count-q.frame_base
      q.starts+=1
      q.mark("real-Game-start-new-enter")
      result=super
      q.mark("real-Game-start-new-return")
      result
    end
  end
end

# Isolated Galar house New Game and reciprocal native Action doors.
module BlueGalarG01R
  MARKER="MAPID_GALAR_G01R_NATIVE_FIRST_HOP_BATTLE_WON".freeze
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
    names=if first && first[0]==:choose
      BlueGalarApprovedOpening::MOVES.keys.map{|s|GameData::Species.get(s).name}+[_INTL("Agora não")]
    elsif first && first[0]==:confirm
      [_INTL("Yes"),_INTL("No")]
    end
    names&.map{|s|defined?(BlueLocale) ? BlueLocale.translate(s) : s}
  end

  # The harness never assigns index or returns a fake menu answer. It moves the
  # observed native window using DOWN then emits USE only when at that index.
  module WindowTap
    def update
      p=BlueGalarG01R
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
      BlueGalarG01R.poll_deadline
      super
    end
    def repeat?(key,*args)
      p=BlueGalarG01R
      if p.window_update && key==Input::DOWN && p.selection&.first &&
         p.window.index<p.selection.first[1] && !p.shifted
        p.shifted=true
        p.down_moves+=1
        return true
      end
      super
    end
    def trigger?(key,*args)
      p=BlueGalarG01R
      if key==Input::USE && p.selection&.first && p.window &&
         caller_locations(1,8).find{|loc| loc.base_label!="trigger?"}&.base_label=="pbShowCommands" &&
         p.window.index==p.selection.first[1]
        p.uses<<p.selection.shift
        p.window=nil
        return true
      end
      super
    end
  end
  class << self
    attr_accessor :target_window,:battle_scene,:fight_target,:battle_ops,:fight_moves,:engine_starts,
                  :engine_end,:battle_mode,:battle_deadline,:engine_roster,:engine_faints,:battle_messages,
                  :native_trace_seen,:next_heartbeat
  end
  HOP={map:7000,id:3,xy:[41,16],approach:[42,16],direction:4}.freeze
  HOP_CHAR="trainer_BLUE_GALAR_HOP_QA".freeze

  # Runner-only breadcrumbs. Instrument real engine calls without changing their return,
  # RNG, pending result, hit points, animations or character assets.
  ENGINE_STAGES=%i[pbEnsureParticipants pbStartBattleCore pbSetUpSides create_ai_objects
                   pbStartBattle pbInitSprites pbStartBattleSendOut pbTrainerSendOut
                   pbBeginCommandPhase pbCommandMenu pbCommandMenuEx pbFightMenu pbDisplay
                   pbDisplayPausedMessage pbDisplayMessage pbShowCommands pbLevelUp
                   pbLearnMove pbEndOfBattle pbGainMoney].freeze

  def self.trace_native
    self.native_trace_seen={}
    TracePoint.new(:call,:raise) do |trace|
      method=trace.method_id
      raised=trace.event==:raise
      next unless raised || ENGINE_STAGES.include?(method)
      source=File.basename(trace.path.to_s)
      err=trace.raised_exception if raised
      key=raised ? [source,trace.lineno,err.class.to_s] : [method,source,trace.lineno]
      next if native_trace_seen.key?(key) || native_trace_seen.size>=65
      native_trace_seen[key]=true
      summary=raised ? err.class.to_s+" "+err.message.to_s.lines.first.to_s.strip : method.to_s
      checkpoint(("engine-observer #{source}:#{trace.lineno} #{summary}").encode("ASCII",invalid: :replace,undef: :replace)[0,450])
    end
  end

  module GraphicsWatchTap
    def update(*args)
      p=BlueGalarG01R
      if p.battle_mode && p.engine_starts.to_i>0 && System.uptime>=p.next_heartbeat
        p.next_heartbeat=System.uptime+12
        path=caller_locations(1,7).map(&:base_label).join(">")
        p.checkpoint("engine-alive #{path} commands=#{p.battle_ops} moves=#{p.fight_moves.size} messages=#{p.battle_messages.size}")
        raise "real Hop native graphics polling timed out at #{path}" if System.uptime>p.battle_deadline
      end
      super
    end
  end

  module EngineBattleTap
    def pbStartBattle(*args)
      p=BlueGalarG01R
      return super unless p.battle_mode
      p.engine_starts+=1
      p.engine_roster=@party2.map{|m|[m.species,m.level,m.moves.map(&:id),m.ability_id]}
      p.checkpoint("actual-Battle-engine-enter")
      result=p.trace_native.enable { super }
      p.engine_end=result
      p.engine_faints=@party2.map(&:fainted?)
      p.checkpoint("actual-Battle-engine-outcome-#{result}")
      result
    rescue StandardError => e
      p.checkpoint(("actual-Battle-engine-exception "+e.full_message).encode("ASCII",invalid: :replace,undef: :replace)[0,1700]) if p&.battle_mode
      raise
    end
  end
  module RealBattleMenus
    def pbCommandMenuEx(*args)
      p=BlueGalarG01R
      return super unless p.battle_mode
      p.battle_scene=self
      p.target_window=:command
      result=super
      raise "native Fight command was not selected" unless result==0
      p.battle_ops+=1
      result
    ensure
      p.target_window=nil if p
    end
    def pbFightMenu(idx,*args,&block)
      p=BlueGalarG01R
      return super unless p.battle_mode
      p.battle_scene=self
      p.target_window=:move
      mon=@battle.battlers[idx]
      wanted=[:EMBER,:TACKLE].map{|id|mon.moves.index{|move|move.id==id && move.pp>0}}.compact.first
      raise "player no longer has a usable authored attack" unless wanted
      p.fight_target=wanted
      super(idx,*args) do |answer|
        chosen=block.call(answer)
        p.fight_moves<<mon.moves[answer].id if chosen && answer>=0
        chosen
      end
    ensure
      p.target_window=nil if p
    end
  end
  module RealBattleInput
    def update(*args)
      p=BlueGalarG01R
      raise "real Hop battle observer timed out" if p.battle_mode && System.uptime>p.battle_deadline
      super
    end
    def trigger?(key,*args)
      p=BlueGalarG01R
      if p.battle_mode
        method=caller_locations(1,10).find{|loc|loc.base_label!="trigger?"}&.base_label
        if p.target_window && p.battle_scene
          is_cmd=p.target_window==:command && method=="pbCommandMenuEx"
          is_move=p.target_window==:move && method=="pbFightMenu"
          if is_cmd || is_move
            sprites=p.battle_scene.instance_variable_get(:@sprites)
            cw=sprites[is_cmd ? "commandWindow" : "fightWindow"]
            want=is_cmd ? 0 : p.fight_target
            have=cw.index
            if have==want
              return true if key==Input::USE
            else
              actual=(have/2!=want/2) ? (have/2<want/2 ? Input::DOWN : Input::UP) :
                (have%2<want%2 ? Input::RIGHT : Input::LEFT)
              return true if key==actual
            end
          end
        elsif key==Input::USE && p.engine_starts.to_i>0 && p.engine_end.nil? &&
            (["pbDisplayMessage","pbDisplay","pbDisplayPausedMessage","pbShowCommands","pbMessageDisplay"].include?(method) ||
             (method=="pbTopRightWindow" && caller_locations(1,16).any?{|loc|loc.base_label=="pbLevelUp"})) &&
            System.uptime-p.battle_messages.last.to_f>0.18
          p.checkpoint("confirmed-native-level-up-window") if method=="pbTopRightWindow"
          p.battle_messages<<System.uptime
          return true
        end
      end
      super
    end
  end
  module NoSaves
    def save(*)
      raise "G01R cannot save"
    end
    def load(*)
      raise "G01R cannot load"
    end
    def start_new(*)
      raise "Direct isolated native System start may run just once" unless BlueGalarG01R.starts==0 && BlueGalarG01R.pressed==0
      BlueGalarG01R.starts+=1
      BlueGalarG01R.checkpoint("native-start-new-enter")
      r=super
      BlueGalarG01R.checkpoint("native-start-new-return")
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
    BlueGalarG01R.checkpoint("threshold-#{pos.join('-')}-before-action")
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
    BlueGalarG01R.checkpoint("threshold-#{pos.join('-')}-engine-transfer")
    $scene.transfer_player
    BlueGalarG01R.checkpoint("threshold-#{pos.join('-')}-new-map")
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
    page.graphic.character_name=BlueGalarG01R::LEON
    page.graphic.direction=2
    script=if label==:meeting
      'result=BlueGalarApprovedOpening.meet_leon!(self); '+
      'pbMessage(_INTL("Leon: Vamos voltar para Postwick. Quero apresentar três parceiros." )+92.chr+"wtnp[10]") if result; '+
      'BlueGalarG01R.capture(result)'
    else
      'BlueGalarG01R.capture(BlueGalarApprovedOpening.offer_starter!(self))'
    end
    page.list=[RPG::EventCommand.new(355,0,[script]),RPG::EventCommand.new(0,0,[])]
    raw.events[e.id]=e
  end
  def self.actor_action(label,binding)
    p=BlueGalarG01R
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
  def self.region_marker
    rows=BlueRegionStart::GALAR_OPENING_FILES.map do |path|
      raw=File.binread(path)
      [path,raw.bytesize,"%08x" % Zlib.crc32(raw)].join("|")
    end
    (["BLUE_GALAR_OPENING_SHARED_QA_V1",BlueRegionStart::GALAR_OPENING_PREDECESSOR,"7021,7,7"]+rows).join("\n")+"\n"
  end


  def self.add_hop(town)
    p=BlueGalarG01R
    binding=p::HOP
    e=RPG::Event.new(*binding[:xy])
    e.id=binding[:id]
    e.name=BlueGalarFirstHopBattle::EVENT_NAME
    need(!town.events.key?(e.id),"Hop would overwrite another local native event")
    page=e.pages.fetch(0)
    page.trigger=0
    page.through=false
    page.graphic.character_name=p::HOP_CHAR
    page.graphic.direction=6
    page.list=[
      RPG::EventCommand.new(355,0,["BlueGalarG01R.capture(BlueGalarFirstHopBattle.challenge(self))"]),
      RPG::EventCommand.new(0,0,[])]
    town.events[e.id]=e
  end

  def self.hop_action
    p=BlueGalarG01R
    b=p::HOP
    e=$game_map.events.fetch(b[:id])
    need(pos==[7000,*b[:approach]] && [e.x,e.y]==b[:xy] && e.character_name==p::HOP_CHAR &&
         e.name==BlueGalarFirstHopBattle::EVENT_NAME && e.trigger==0 && !e.over_trigger? && idle?,
         "actual local Hop Action binding differs")
    p.result=nil
    $game_player.turn_generic(b[:direction])
    need($game_player.check_event_trigger_there([0]) && e.starting,"Hop Action did not reach the native event")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(e),"wrong local trainer event")
    deadline=System.uptime+155
    until !i.running?
      need(System.uptime<deadline,"native Hop Action timed out")
      Graphics.update
      Input.update
      i.update
    end
    need(idle? && pos==[7000,*b[:approach]] && !p.result.nil?,"Hop moved the player or never returned")
    p.result
  end

  def self.shared_owner?(method,owner)
    while method
      return true if method.owner==owner
      method=method.super_method
    end
    false
  end

  def self.start_live_title
    q=BlueGalarTitleWitness
    q.profile=@profile
    q.mode="title_galar"
    q.remaining=["new","galar"]
    q.inputs,q.router,q.notice_inputs=[],[],[]
    q.notice=q.notice_closed=false
    q.starts=0
    need(PokemonLoad_Scene.ancestors.include?(BlueKantoTitle::Scene) &&
         shared_owner?(Game.method(:start_new),BlueRegionStart::NewGame),"not the actual G01Q shared chooser")
    namespace=[SaveData::SAVE_DIR,SaveData.get_full_path("File A")]
    point=[$data_system.start_map_id,$data_system.start_x,$data_system.start_y]
    need(point!=[7021,7,7],"forbidden System start shortcut")
    Game.set_up_system
    Window_CommandPokemon.prepend(q::WindowTap)
    Input.singleton_class.prepend(q::InputTap)
    Game.singleton_class.prepend(q::GameTap)
    BlueKantoTitle.singleton_class.prepend(q::RouterTap)
    PokemonLoad_Scene.prepend(q::ChooserTap)
    q.deadline=System.uptime+65
    q.frame_base=Graphics.frame_count
    Graphics.update
    PokemonLoadScreen.new(PokemonLoad_Scene.new).pbStartLoadScreen
    need(q.remaining.empty? && q.inputs==["new","galar"] && q.router==[:integrated] &&
         q.starts==1 && q.title_frames>0 && pos==[7021,7,7] &&
         BlueRegions.snapshot.values_at("initial","current")==["GALAR","GALAR"] &&
         BlueGalarApprovedOpening.phase==:opening &&
         point==[$data_system.start_map_id,$data_system.start_x,$data_system.start_y] &&
         namespace==[SaveData::SAVE_DIR,SaveData.get_full_path("File A")],
         "failed to reproduce G01Q native title")
    q.remaining=nil
  end

  def self.run
    m=ENV.fetch("BLUE_GALAR_L_MODE")
    if m=="compile"
      paths=Compiler.get_all_pbs_files_to_compile
      ty=paths.fetch(:TrainerType)[1]
      teams=paths.fetch(:Trainer)[1]
      need(ty.any?{|f|f.end_with?("trainer_types_galar_first_hop.txt")} &&
           teams.any?{|f|f.end_with?("trainers_galar_first_hop.txt")},"native PBS compiler omitted the authored files")
      Compiler.compile_trainer_types(*ty)
      Compiler.compile_trainers(*teams)
      return g01l_plain_compile
    end
    need(m=="hop_scorbunny","unexpected native Hop scenario")
    wanted=:SCORBUNNY
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         Dir.empty?(@saves) && token.match?(/\A[0-9a-f]{24}\z/),"not an empty isolated Game.exe profile")
    BlueGalarG01R.checkpoint_dir=@profile
    BlueGalarG01R.checkpoint("native-entry")
    data="Data/System.rxdata"
    town_path="Data/Map7000.rxdata"
    inside_path="Data/Map7021.rxdata"
    station_path="Data/Map7001.rxdata"
    marker=BlueRegionStart::GALAR_OPENING_READY
    need(!File.exist?(marker),"unexpected pre-existing Galar ready proof")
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
    make_action(town,"Postwick: porta da casa",9,17,BlueGalarG01R::IN)
    make_action(inside,"Casa de Postwick: saida sul",14,13,BlueGalarG01R::OUT)
    add_leon(station,:meeting,BlueGalarG01R::STATION)
    add_leon(town,:yard,BlueGalarG01R::YARD)
    need(load_data("Data/map_connections.dat").none?{|row|row.values_at(0,3).include?(7021)},
         "home must not be a map seam")
    begin
      save_data(town,town_path)
      save_data(inside,inside_path)
      save_data(station,station_path)
      File.binwrite(marker,region_marker)
      need(BlueRegionStart.galar_spawn==[7021,7,7],"exact G01Q readiness did not accept staged opening")
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,@saves.freeze)
      $DEBUG=false
      MapFactoryHelper.clear
      p=BlueGalarG01R
      g=BlueGalarApprovedOpening
      start_live_title
      p.checkpoint("actual-G01Q-title-home-opening")
      # The G01Q manifest covers exactly its known prologue. This scratch-only
      # battle event is added after that witness, before entering Postwick.
      File.delete(marker)
      add_hop(town)
      save_data(town,town_path)
      BlueGalarFirstHopBattle::TEAMS.each_value do |version,second|
        authored=BlueGalarFirstHopBattle.compiled_team(version,second)
        need(authored && authored.base_money==80 && !BlueGalarFirstHopBattle.authored_opponents?([authored]),
             "native compiled Hop PBS variant/prize mismatch or tutorial scope leaked")
      end
      p.selection=nil
      p.uses=[]
      p.down_moves=0
      Input.singleton_class.prepend(p::InputTap)
      Window_CommandPokemonEx.prepend(p::WindowTap)
      Battle.prepend(p::EngineBattleTap)
      Battle::Scene.prepend(p::RealBattleMenus)
      Input.singleton_class.prepend(p::RealBattleInput)
      Graphics.singleton_class.prepend(p::GraphicsWatchTap)
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @door_transfers=[]
      # The branch contains no live encounters yet; do not toggle storyline flags.
      frame=Graphics.frame_count
      BlueGalarG01R.checkpoint("home-render-entry")
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      colors=native_colors
      walk(14,12)
      door_action(2,[14,13],p::OUT,[7000,9,18])
      walk(42,16)
      need(actor_action(:yard,p::YARD)==:not_ready && $player.party.empty? && g.starter_receipt.nil? &&
           g.phase==:opening,"starter incorrectly granted before first station meeting")
      need(hop_action==:not_ready && BlueGalarFirstHopBattle.completion_receipt.nil?, "Hop battle opened early")
      p.checkpoint("native-Hop-early-rejected")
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
      need(BlueGalarFirstHopBattle.completion_receipt.nil?,"starter award silently completed Hop battle")
      p.menu_for([[:confirm,1]])
      pre_money=$player.money
      pre_wins=$stats.trainer_battles_won
      pre_losses=$stats.trainer_battles_lost
      pre_outcome=$game_variables[1]
      need(hop_action==:declined && p.selection.empty? && BlueGalarFirstHopBattle.completion_receipt.nil? &&
           $stats.trainer_battles_won==pre_wins && new_mon.hp==new_mon.totalhp,
           "declining Hop altered battle, party or milestone")
      p.checkpoint("actual-Hop-decline-before-battle")
      p.menu_for([[:confirm,0]])
      p.engine_starts=0
      p.battle_ops=0
      p.fight_moves=[]
      p.battle_messages=[]
      p.battle_deadline=System.uptime+100
      p.next_heartbeat=System.uptime
      p.battle_mode=true
      begin
        need(hop_action==:completed && p.selection.empty?,"native Hop Action did not complete an actual battle")
      ensure
        p.battle_mode=false
      end
      receipt=BlueGalarFirstHopBattle.completion_receipt
      decision=p.engine_end
      win=decision==1
      money_delta=$player.money-pre_money
      # A natural defeat is valid progression in SwSh; stock Decades still
      # deducts a level-dependent amount. Record that separately, not as fidelity.
      expected_loss_spend=-[pre_money,8*new_mon.level].min
      invariants={
        "exactly_one_engine_resolution"=>p.engine_starts==1 && [1,2,5].include?(decision),
        "expect_foes_fainted_on_win"=>!win || p.engine_faints==[true,true],
        "original_foe_rosters"=>p.engine_roster==[BlueGalarFirstHopBattle::WOOL,BlueGalarFirstHopBattle::TEAMS.fetch(wanted)[1]],
        "native_input_counts"=>p.battle_ops>=2 && p.fight_moves.length>=2 && p.battle_messages.length>0,
        "bound_native_receipt"=>receipt && receipt[:decision]==decision && receipt[:owner_id]==$player.id &&
                                  receipt[:starter_personal_id]==new_mon.personalID,
        "same_owned_individual"=>$player.party.first.equal?(new_mon),
        "exact_native_stats"=>$stats.trainer_battles_won==pre_wins+(win ? 1 : 0) &&
                             $stats.trainer_battles_lost==pre_losses+(win ? 0 : 1),
        "actual_native_wallet"=>win ? money_delta==400 : [0,expected_loss_spend].include?(money_delta),
        "same_location_able_no_blackout"=>pos==[7000,42,16] && new_mon.able?,
        "unrelated_outcome_var_preserved"=>$game_variables[1]==pre_outcome
      }
      p.checkpoint("post-native-result "+invariants.map{|name,ok|name+"="+ (!!ok).to_s}.join(" "))
      p.checkpoint("native engine foe roster #{p.engine_roster.inspect}")
      p.checkpoint("native result diagnostics decision=#{decision} money_delta=#{money_delta} foes_fainted=#{p.engine_faints.inspect}")
      need(invariants.values.all?,"native Hop post-battle assertion failed: #{invariants.reject{|_k,ok|ok}.keys.join(', ')}")
      need(hop_action==:already_battled && p.engine_starts==1 &&
        BlueGalarFirstHopBattle.completion_receipt==receipt,"one Hop battle was counted twice")
      need(g.phase==:granted && $PokemonGlobal.instance_variables.none?{|k|k.to_s.match?(/weald/i)} &&
        [7022,7023,7024].none?{|id|maps.key?(id)} && Dir.empty?(@saves),"Hop battle falsely mounted or completed Weald")
      frames=Graphics.frame_count-frame
      need(@crossings==[[7000,7011,14,25],[7011,7001,16,46],[7001,7011,17,0],[7011,7000,32,0]] &&
           frames>0 && $DEBUG==false,"native prologue or battle was not the real physical flow")
      step_marker=win ? BlueGalarG01R::MARKER : "MAPID_GALAR_G01R_NATIVE_FIRST_HOP_NO_WIN"
      File.binwrite(File.join(@profile,"hop.json"),
        "{\"mode\":\"#{m}\",\"nonce\":\"#{token}\",\"marker\":\"#{step_marker}\","+
        "\"player_starter\":\"SCORBUNNY\",\"first_foe\":[\"WOOLOO\",3],\"second_foe\":[\"GROOKEY\",5],"+
        "\"real_fight_commands\":#{p.battle_ops},\"real_move_acceptances\":#{p.fight_moves.length},"+
        "\"physical_moves_before_battle\":#{@moves},\"native_frames\":#{frames},\"created_saves\":0,"+
        "\"proved_q_title\":true,\"engine_decision\":#{decision},\"same_individual\":true,\"trainer_battle_won\":#{win},"+
        "\"reward\":#{win ? money_delta : 0},\"money_delta\":#{money_delta},\"returned_without_blackout\":true,\"declined\":true,\"early_refused\":true,\"duplicate_refused\":true,\"weald_completed\":false}\n")
    ensure
      originals.each{|p,b|File.binwrite(p,b)}
      File.delete(marker) if File.file?(marker)
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
