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

  def self.leon(map,kind,xy)
    e=RPG::Event.new(*xy)
    e.id=2
    e.name=BlueGalarApprovedOpening::ACTOR_NAMES.fetch(kind)
    page=e.pages.fetch(0)
    page.trigger=0
    page.through=false
    page.graphic.character_name="NPC_SWSH_Leon"
    page.graphic.direction=2
    script = if kind==:meeting
      'if BlueGalarApprovedOpening.meet_leon!(self); pbMessage(_INTL("Leon: Vamos voltar para Postwick.")); end'
    else
      'BlueGalarApprovedOpening.offer_starter!(self)'
    end
    page.list=[RPG::EventCommand.new(355,0,[script]),RPG::EventCommand.new(0,0,[])]
    need(!map.events.key?(2),"Leon event ID already used")
    map.events[e.id]=e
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

  def self.owners(m)
    found=[]
    while m
      found << m.owner
      m=m.super_method
    end
    found
  end

  def self.run
    mode=ENV.fetch("BLUE_GALAR_L_MODE")
    return g01l_plain_compile if mode=="compile"
    q=BlueGalarTitleWitness
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         Dir.empty?(@saves) && token.match?(/\A[0-9a-f]{24}\z/),"not a fresh isolated native profile")
    q.profile=@profile
    q.mode=mode
    q.remaining=q::PLANS.fetch(mode).dup
    q.inputs,q.router,q.notice_inputs=[],[],[]
    q.notice=q.notice_closed=false
    q.starts=0
    need(defined?(BlueKantoTitle::Scene) && defined?(BlueRegionStart::NewGame) &&
         owners(PokemonLoad_Scene.instance_method(:pbChoose)).include?(BlueKantoTitle::Scene) &&
         owners(Game.method(:start_new)).include?(BlueRegionStart::NewGame) &&
         owners(SaveData.method(:load_new_game_values)).include?(BlueRegionStart::SaveValues),
         "title route not supplied by actual compiled shared plugin")
    q.mark("live-shared-title-and-regionstart-owners")
    point=[$data_system.start_map_id,$data_system.start_x,$data_system.start_y]
    need(point!=[7021,7,7] && pbRgssExists?(sprintf("Data/Map%03d.rxdata",point[0])),
         "System starts at Galar without shared region selection")
    path=BlueRegionStart::GALAR_OPENING_READY
    need(!File.exist?(path) && BlueRegionStart.galar_spawn.nil?,"baseline unexpectedly advertises Galar")
    town_path="Data/Map7000.rxdata"
    home_path="Data/Map7021.rxdata"
    station_path="Data/Map7001.rxdata"
    originals=[town_path,home_path,station_path].to_h{|f|[f,File.binread(f)]}
    town=load_data(town_path)
    home=load_data(home_path)
    station=load_data(station_path)
    make_action(town,"Postwick: porta da casa",9,17,[0,7021,14,12,8,0])
    make_action(home,"Casa de Postwick: saida sul",14,13,[0,7000,9,18,2,0])
    leon(town,:yard,[42,15])
    leon(station,:meeting,[14,41])
    begin
      save_data(town,town_path)
      save_data(home,home_path)
      save_data(station,station_path)
      proof=region_marker
      # Corrupt one checked native payload row, not the region label. This
      # ensures the unavailable menu path is really backed by a failing gate.
      File.binwrite(path,proof.sub(/\|[0-9a-f]{8}\n/,"|00000000\n"))
      need(BlueRegionStart.galar_spawn.nil?,"corrupt native manifest is accepted")
      File.binwrite(path,proof) unless mode=="title_unavailable"
      need(BlueRegionStart.galar_spawn==(mode=="title_unavailable" ? nil : [7021,7,7]),
           "staged Galar proof eligibility disagrees")
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,@saves.freeze)
      namespace=[SaveData::SAVE_DIR,SaveData.get_full_path("File A")]
      $DEBUG=false
      MapFactoryHelper.clear
      need(Settings::LANGUAGES.length<=1,"unexpected extra language picker")
      Game.set_up_system
      old_player,old_global=$player,$PokemonGlobal
      old_party=old_player&.party
      old_party_items=old_party&.dup
      Window_CommandPokemon.prepend(q::WindowTap)
      Input.singleton_class.prepend(q::InputTap)
      Game.singleton_class.prepend(q::GameTap)
      BlueKantoTitle.singleton_class.prepend(q::RouterTap)
      PokemonLoad_Scene.prepend(q::ChooserTap)
      Object.prepend(q::MessageTap)
      expected=q::PLANS.fetch(mode)
      q.deadline=System.uptime+65
      q.frame_base=Graphics.frame_count
      Graphics.update
      PokemonLoadScreen.new(PokemonLoad_Scene.new).pbStartLoadScreen
      # SaveData.load_new_game_values natively sets Graphics.frame_count=0.
      # Count the title at the real handoff, before that reset, not across it.
      frames=q.starts==1 ? q.title_frames : Graphics.frame_count-q.frame_base
      need(q.remaining.empty? && q.inputs==expected && q.router==[mode=="title_galar" ? :integrated : :cancel],
           "native region picker returned a different interaction path")
      need(frames>0,"native title did not render frames before leaving its menu sequence")
      need(namespace==[SaveData::SAVE_DIR,SaveData.get_full_path("File A")] && Dir.empty?(@saves),
           "native title changed the shared namespace or created a save")
      need(point==[$data_system.start_map_id,$data_system.start_x,$data_system.start_y],
           "native shared System point was not restored")
      need(BlueRegionStart.instance_variable_get(:@requested_initial).nil?,"pending Galar choice leaked")
      if mode=="title_galar"
        need(q.starts==1 && pos==[7021,7,7] && $scene.is_a?(Scene_Map) && $player.party.empty? &&
          BlueRegions.snapshot.values_at("initial","current")==["GALAR","GALAR"] &&
          BlueGalarApprovedOpening.phase==:opening && BlueGalarApprovedOpening.starter_receipt.nil?,
          "stock title did not enter the native Galar prologue")
        $scene.send(:createSpritesets)
        Graphics.transition(0)
        Graphics.update
        need(native_colors>4,"native title-selected house is not visible")
        $scene.send(:disposeSpritesets)
        q.mark("stock-title-entered-visible-native-Galar-7021")
      else
        need(q.starts==0 && $scene.nil? && $player.equal?(old_player) && $PokemonGlobal.equal?(old_global) &&
             $player&.party.equal?(old_party) && $player&.party==old_party_items &&
             (q.notice_closed==(mode=="title_unavailable")),"cancel/unavailable initialized game or touched party")
      end
      pos_result=mode=="title_galar" ? "[7021,7,7]" : "null"
      result=q::MARKER
      File.binwrite(File.join(@profile,"title.json"),
        "{\"mode\":\"#{mode}\",\"nonce\":\"#{token}\",\"marker\":\"#{result}\","+
        "\"real_start_calls\":#{q.starts},\"start\":#{pos_result},\"interactions\":#{q.inputs.size},"+
        "\"frames\":#{frames},\"native_shared_owners\":true,\"same_save_namespace\":true,\"saved\":0,"+
        "\"notice_closed\":#{q.notice_closed},\"old_system_restored\":true}\n")
    ensure
      originals.each{|p,b|File.binwrite(p,b)}
      File.delete(path) if File.file?(path)
    end
  end
end
