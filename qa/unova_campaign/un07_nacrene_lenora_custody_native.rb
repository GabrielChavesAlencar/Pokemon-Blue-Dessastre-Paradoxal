module BlueUnovaLenoraStoneQA
  CUE="RELIC_JUNIPER_CALLED_AFTER_EXIT".freeze
  PAID="UNOVA_BW1_NEUTRAL_STONE_CUSTODY".freeze
  ITEM=:UNOVA_QA_SEALED_STONE
  def self.deliver
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4035 || !$game_player ||
      [$game_player.x,$game_player.y]!=[20,8] || $game_player.direction!=8 || !GameData::Item.exists?(ITEM)
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    flags=state.fetch("field_events")
    marks=flags.fetch("UNOVA",[])
    return false unless marks.include?(CUE) && !marks.include?(PAID)
    @busy=true
    begin
      return false unless $bag.add_all(ITEM,1)
      flags["UNOVA"]=marks+[PAID]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaLenoraStoneQAProof
  QA=BlueMapIDComposedQA
  E=BlueUnovaLenoraStoneQA
  def self.face
    QA.path_to([20,8]).each { |step| QA.step(step) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"Lenora is not reachable outside the museum")
    it=QA.start_interpreter(1)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Lenora scene transferred or stalled")
      Graphics.update if it.running?
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile was reused")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    data=Module.new
    data.const_set(:REGISTRY,load_data("Data/blue-unova-nacrene-stone-registry.dat"))
    Object.const_set(:BlueRegionData,data)
    load File.expand_path("Data/blue-unova-nacrene-stone-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4035) && ![4036,4037,4040,4046,4068].any? { |n| infos.key?(n) },
      "the Lenora trial may mount only the exterior")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,40,17]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::Item.register({id:E::ITEM,real_name:"Relíquia selada de Unova (QA)",pocket:8,price:0,
      field_use:0,consumable:false,flags:["KeyItem"],real_description:"A natureza da relíquia não foi revelada."})
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"failed to prepare Freeze")
    face
    QA.require!(flags["UNOVA"].empty? && $bag.quantity(E::ITEM)==0,"Lenora paid before the report")
    flags["UNOVA"]=[E::CUE]
    state["current"]="KANTO"
    face
    QA.require!(flags["UNOVA"]==[E::CUE] && $bag.quantity(E::ITEM)==0,"foreign region borrowed the relic")
    state["current"]="UNOVA"
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaLenoraStoneQA::ITEM && $blue_lenora_refuses
        super
      end
    end)
    $blue_lenora_refuses=true
    face
    QA.require!(flags["UNOVA"]==[E::CUE] && $bag.quantity(E::ITEM)==0,"failed handoff marked custody")
    $blue_lenora_refuses=false
    face
    face
    QA.require!(flags["UNOVA"]==[E::CUE,E::PAID] && $bag.quantity(E::ITEM)==1 &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_unova_dragon_choice),"custody fixed a species or duplicated the item")
    QA.path_to([40,17]).each { |step| QA.step(step) }
    QA.require!(QA.position==[4035,40,17] && Dir.empty?(saves),"relic handoff interfered with departure")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:1:0|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaLenoraStoneQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaLenoraStoneQANoModal)
  PluginManager.runPlugins
  BlueUnovaLenoraStoneQAProof.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
