# Hosted QA: actual native Action with production denial and distinct dry-only grant.
module BlueGalarWealdProbe
  MARKER="MAPID_GALAR_WEALD_V2_NATIVE_DRY_ACTION_PAIR_OK".freeze
  START=[7000,42,16].freeze
  class << self
    attr_accessor :dry_ready,:calls
  end
  module DryGate
    def legitimate_visit?(side)
      BlueGalarWealdProbe.calls << "qa-#{side}"
      BlueGalarWealdProbe.dry_ready==true
    end
  end
  module ProductionAudit
    def legitimate_visit?(side)
      BlueGalarWealdProbe.calls << "real-#{side}"
      super
    end
  end
  module NoSaves
    def save(*)
      raise "Weald dry probe cannot save"
    end
    def load(*)
      raise "Weald dry probe cannot load"
    end
  end
end

module BlueGalarG01LWindows
  class << self
    alias weald_historical_compile run
  end

  def self.make_weald_action(map,side)
    d=BlueGalarWealdDoor::PAIR.fetch(side)
    need(map.events.empty?,"refusing to overwrite native events")
    e=RPG::Event.new(*d[:cap])
    e.id=BlueGalarWealdDoor::EID
    e.name=d[:name]
    page=e.pages.fetch(0)
    page.through=false
    page.trigger=0
    page.graphic.character_name=""
    page.list=[
      RPG::EventCommand.new(111,0,[12,"BlueGalarWealdDoor.allowed?(self, :#{side})"]),
      RPG::EventCommand.new(201,1,d[:destination].dup),
      RPG::EventCommand.new(0,1,[]),
      RPG::EventCommand.new(412,0,[]),
      RPG::EventCommand.new(0,0,[])
    ]
    map.events[e.id]=e
  end

  def self.weald_action(side,expected)
    d=BlueGalarWealdDoor::PAIR.fetch(side)
    before=pos
    dir=d[:face]
    event=$game_map.events.fetch(BlueGalarWealdDoor::EID)
    need(idle? && before==[d[:map],*d[:stand]] && d[:cap]==[event.x,event.y] &&
      !event.starting && !event.over_trigger? && event.trigger==0 &&
      !$game_player.passable?(before[1],before[2],dir) &&
      event.list.map(&:code)==[111,201,0,412,0] && event.list[1].parameters==d[:destination],
      "unexpected Weald Action page or collision at #{before}")
    $game_player.turn_generic(dir)
    need($game_player.check_event_trigger_there([0]) && event.starting,
      "native Action did not choose the intended event at #{before}")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(event) && BlueGalarWealdDoor.contact?(i,side),
      "native interpreter did not bind the exact intended Action event")
    deadline=System.uptime+8
    while i.running? && !$game_temp.player_transferring
      Graphics.update
      Input.update
      i.update
      need(System.uptime<deadline,"native Weald event timed out")
    end
    if expected
      need($game_temp.player_transferring,"native interpreter did not request transfer at #{before}")
      $scene.transfer_player
      while i.running?
        i.update
        need(System.uptime<deadline,"native Weald interpreter did not finish")
      end
      need(idle? && pos==d[:destination].values_at(1,2,3) && $game_player.direction==d[:destination][4],
           "native Action arrived at wrong map, tile or direction: #{pos}")
      @actions << [before[0],*pos]
    else
      need(idle? && pos==before,"closed real story gate unexpectedly moved player: #{pos}")
      @denials << before
    end
  end

  def self.run
    mode=ENV.fetch("BLUE_GALAR_L_MODE")
    if mode=="compile"
      need(!File.exist?("Data/Map7022.rxdata"),"Weald mounted before native compile")
      return weald_historical_compile
    end
    need(mode=="weald","wrong Weald phase")
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         Dir.empty?(@saves) && token.match?(/\A[0-9a-f]{24}\z/),"unsafe Weald test profile")
    idx=load_data("Data/MapInfos.rxdata")
    roles=load_data("Data/Tilesets.rxdata")
    graph=load_data("Data/map_connections.dat")
    need([7000,7011,7022].all?{|x|idx.key?(x)} && !idx.key?(7001) && !idx.key?(7021) &&
      graph.none?{|r|r.values_at(0,3).include?(7022)},"unexpected peer or cardinal seam")
    town="Data/Map7000.rxdata"
    forest="Data/Map7022.rxdata"
    system="Data/System.rxdata"
    originals=[town,forest,system].to_h { |f| [f,File.binread(f)] }
    begin
      pm,wm=load_data(town),load_data(forest)
      need([wm.width,wm.height]==[50,72] && roles[wm.tileset_id].tileset_name=="QA_Galar_Weald_7022_V2" &&
        pm.encounter_list.empty? && wm.encounter_list.empty?,"wrong approved dry input")
      make_weald_action(pm,:postwick)
      make_weald_action(wm,:weald)
      save_data(pm,town)
      save_data(wm,forest)
      s=load_data(system)
      s.start_map_id,s.start_x,s.start_y=*BlueGalarWealdProbe::START
      save_data(s,system)
      $data_system=s
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,@saves.freeze)
      $DEBUG=false
      MapFactoryHelper.clear
      need(Settings::LANGUAGES.length<=1,"interactive language chooser")
      Game.set_up_system
      Graphics.update
      Game.singleton_class.prepend(BlueGalarWealdProbe::NoSaves)
      Game.start_new
      need(pos==BlueGalarWealdProbe::START && $player.party.empty? && $scene.is_a?(Scene_Map),
           "not fresh native Postwick")
      need(defined?(BlueGalarFirstHopBattle) && defined?(BlueGalarApprovedOpening) &&
        BlueGalarFirstHopBattle.completion_receipt.nil? && BlueGalarApprovedOpening.starter_receipt.nil?,
        "real story controllers not loaded or cold QA seed contains a story receipt")
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @actions=[]
      @denials=[]
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      frame=Graphics.frame_count
      BlueGalarWealdProbe.calls=[]
      BlueGalarWealdDoor.singleton_class.prepend(BlueGalarWealdProbe::ProductionAudit)
      walk(1,30)
      drive(4,nil,true)
      need(!BlueGalarWealdDoor.allowed?(Object.new,:postwick),"untrusted Action interpreter accepted")
      weald_action(:postwick,false)
      need(BlueGalarWealdProbe.calls==["real-postwick"],"the real gate did not run exactly once on native refusal")

      # A scoped test-only readiness toggle exercises the same renderer, event page and
      # transfer calls. It never sets a starter, a Hop flag, or a forest/story receipt.
      BlueGalarWealdDoor.singleton_class.prepend(BlueGalarWealdProbe::DryGate)
      BlueGalarWealdProbe.dry_ready=true
      weald_action(:postwick,true)
      need(verify_visible_and_terrain.empty?,"visual grass unexpectedly became encounter grass")
      need(dry_path([24,32]).length==78 && dry_path([33,37]).length==82,
           "native passage geometry differs from audited bridges")
      drive(6,nil,true)
      walk(24,32)
      walk(33,37)
      walk(48,66)
      weald_action(:weald,true)
      BlueGalarWealdProbe.dry_ready=false
      weald_action(:postwick,false)
      need(@actions==[[7000,7022,48,66],[7022,7000,1,30]] && @denials==[[7000,1,30],[7000,1,30]] &&
        BlueGalarWealdProbe.calls==["real-postwick","qa-postwick","qa-weald","qa-postwick"] &&
        BlueGalarFirstHopBattle.completion_receipt.nil? && BlueGalarApprovedOpening.starter_receipt.nil? &&
        @crossings.empty? && @blocked==2 && @moves>=82 && idle? && $player.party.empty? && Dir.empty?(@saves),
        "QA outcome duplicated an event or changed no-save scope")
      frames=Graphics.frame_count-frame
      need(frames>0,"no native frames")
      File.binwrite(File.join(@profile,"weald-native.json"),
        "{\"mode\":\"weald\",\"nonce\":\"#{token}\",\"marker\":\"#{BlueGalarWealdProbe::MARKER}\","+
        "\"actions\":[[7000,7022,48,66],[7022,7000,1,30]],\"production_denied\":1,\"qa_disabled_denied\":1,"+
        "\"walk_moves\":#{@moves},\"native_frames\":#{frames},\"cardinal_denials\":2,"+
        "\"story_receipt\":false,\"qa_readiness_override\":true,\"encounters\":0,\"saves\":0}\n")
    ensure
      originals.each{|f,b|File.binwrite(f,b)}
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
