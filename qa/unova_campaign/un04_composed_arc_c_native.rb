module BlueUnovaUN04ArcCQA
  QA=BlueMapIDComposedQA
  DOORS=[
    [4065,1,[51,9],4010,[46,10]], [4010,6,[17,17],4010,[17,52]],
    [4010,7,[17,53],4010,[18,17]], [4010,2,[10,17],4011,[15,46]],
    [4011,15,[15,47],4010,[11,17]], [4010,1,[47,10],4065,[50,9]]
  ].map { |row| %w[source event threshold destination arrival].zip(row).to_h.freeze }.freeze

  def self.interpret(id)
    it=QA.start_interpreter(id)
    deadline=System.uptime+100
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Arc C action timed out")
      Graphics.update if it.running?
    end
  end

  def self.act(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Arc C actor not activated")
    interpret(id)
  end

  def self.touch(id,point)
    QA.start_door({"source"=>$game_map.map_id,"event"=>id,"threshold"=>point})
    interpret(id)
    QA.step(2)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-arc-c-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-arc-c-regions.rb",Dir.pwd)
    Game_Map.prepend(BlueUnovaCasteliaSwitches::MapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4010,4011,4065].all? { |n| infos.key?(n) } &&
      ![4002,4035,4040,4044,4048,4076].any? { |n| infos.key?(n) },"wrong Arc C index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4065,50,9]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [BlueUnovaCasteliaRaid::TYPE,BlueUnovaCasteliaHarlequins::TYPE,BlueUnovaCasteliaBurgh::TYPE].each do |id|
      GameData::TrainerType.register({id:id,real_name:"Unova QA",gender:0,base_money:0,skill_level:32})
    end
    GameData::Item.register({id: :UNOVA_QA_DRAGON_SKULL,real_name:"Caveira de Dragão (QA)",pocket:8,price:0,
       flags:["KeyItem"],consumable:false,real_description:"Peça do museu de Nacrene."})
    stock_ids=%i[TM76 TM076 TM015]
    read_stock=-> { stock_ids.map { |id| a=GameData::Item.get(id); [a.move,a.field_use] } }
    stock=read_stock.call
    QA.require!(stock==[[:STEALTHROCK,5],[:ROCKBLAST,5],[:STRUGGLEBUG,5]] &&
      !GameData::Item.exists?(BlueUnovaCasteliaBurgh::ITEM),"stock TR aliases changed")
    GameData::Item.register({id:BlueUnovaCasteliaBurgh::ITEM,real_name:"TM de Unova - Struggle Bug",pocket:9,
      price:0,field_use:3,move: :STRUGGLEBUG,consumable:false,real_description:"TM regional de QA."})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Arc C fight did not finish" if @rounds>30
        0
      end
      def pbFightMenu(*); raise "moves refused" unless yield(0) || yield(1); end
      def pbChooseTarget(idx,*); @battle.allOtherSideBattlers(idx).first&.index || -1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_arc_c_battles=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        tag=args.first.name
        decision=super
        $blue_arc_c_battles<<[tag,decision]
        decision
      end
    end)
    [BlueUnovaCasteliaIntro,BlueUnovaCasteliaHideout,BlueUnovaCasteliaBurgh].each do |actor|
      actor.define_singleton_method(:pbMessage) { |*| }
    end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO") && BlueRegions.award(state,"UNOVA","BASIC"),
      "could not prepare the prior badge state")
    records=state.fetch("field_events")
    old=[BlueUnovaPinwheelGate::THEFT,BlueUnovaPinwheelGate::PLAN,"PINWHEEL_DRAGON_SKULL_RETURNED"]
    records["UNOVA"]=old.dup
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:FLAMETHROWER),Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    bag=[:SMOKEBALL,:YACHEBERRY,BlueUnovaCasteliaBurgh::ITEM].to_h { |i| [i,$bag.quantity(i)] }
    crystals=BlueRegions.crystal_total(state,0)
    walked=[QA.cross(scene,DOORS[0])]
    act(3,[10,16])
    act(4,[31,32])
    act(5,[17,16])
    walked<<QA.cross(scene,DOORS[1])
    act(8,[17,45])
    touch(9,[23,49])
    walked<<QA.cross(scene,DOORS[2])
    act(4,[31,32])
    walked<<QA.cross(scene,DOORS[3])
    act(13,[12,44])
    BlueUnovaCasteliaSwitches::ROWS.each_with_index do |_,i|
      act(14,[12,37]) if i==1
      touch(2*i+1,BlueUnovaCasteliaSwitches.plate(i,:left))
      touch(2*i+2,BlueUnovaCasteliaSwitches.plate(i,:right))
    end
    act(16,[15,4])
    expected=[["Recruta Plasma",1],["Jack",1],["Kerry",1],["Rick",1],["Louis",1],["Burgh",1]]
    QA.require!($blue_arc_c_battles==expected && records["UNOVA"].size==old.size+24 &&
      BlueRegions.local_achievements(state,"UNOVA").count("INSECT")==1 && BlueRegions.crystal_total(state,0)==crystals+1,
      "Arc C missing real battle, one mark or badge")
    QA.require!([BlueUnovaCasteliaHideout::RESCUE,BlueUnovaCasteliaBurgh::WON,BlueUnovaCasteliaBurgh::PAID].all? do |flag|
      records["UNOVA"].include?(flag)
    end,"Arc C reward marks missing")
    QA.require!(bag.all? { |i,quantity| $bag.quantity(i)==quantity+1 } && $player.party==[strong],
                 "wrong item delta or Munna inserted into player party")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(16,[15,4])
    walked<<QA.cross(scene,DOORS[4])
    walked<<QA.cross(scene,DOORS[5])
    QA.require!(walked.size==6 && QA.position==[4065,50,9] && $blue_arc_c_battles==expected &&
       bag.all? { |i,quantity| $bag.quantity(i)==quantity+1 } && read_stock.call==stock,"Arc C return repeated a battle or reward")
    files=Dir.children(saves)
    QA.require!(files.size<=1 && files.all? { |filename|
      file=File.join(saves,filename)
      filename.match?(/\.rxdata\z/i) && File.file?(file) && File.dirname(File.realpath(file))==saves &&
        File.size(file).between?(1,8_000_000)
    },"unexpected disposable save set")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n6:6:1:24\n"+files.size.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaUN04ArcCNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaUN04ArcCNoModal)
  PluginManager.runPlugins
  BlueUnovaUN04ArcCQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
