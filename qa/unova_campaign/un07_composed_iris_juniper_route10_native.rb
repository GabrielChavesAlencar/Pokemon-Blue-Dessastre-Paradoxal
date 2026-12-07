module BlueUnovaJuniperAfterIris
  ITEM=:MASTERBALL
  PAID="OPELUCID_JUNIPER_MASTER_BALL_PAID".freeze
  def self.at?(x,y)
    !$DEBUG && $game_map && $game_map.map_id==4041 && $game_player &&
      [$game_player.x,$game_player.y]==[x,y]
  end
  def self.gym?
    s=BlueUnovaFennelCut.regional_state
    at?(32,9) && s && BlueRegions.local_achievements(s,"UNOVA").include?("FREEZE")
  end
  def self.route?
    s=BlueUnovaFennelCut.regional_state
    at?(23,0) && s && BlueRegions.local_achievements(s,"UNOVA").include?("LEGEND") &&
      s.fetch("field_events").fetch("UNOVA",[]).include?(PAID)
  end
  def self.gift
    return false unless at?(28,13) && $game_player.direction==8 && GameData::Item.exists?(ITEM)
    s=BlueUnovaFennelCut.regional_state
    return false unless s && BlueRegions.local_achievements(s,"UNOVA").include?("LEGEND")
    e=s.fetch("field_events")
    f=e.fetch("UNOVA",[])
    return false if f.include?(PAID) || !f.include?(BlueUnovaWhiteIrisQA::PAID) || !$bag.add_all(ITEM,1)
    e["UNOVA"]=f+[PAID]
    true
  end
end

module BlueUnovaOpelucidBridge
  MID=4042
  MARKS=%w[OPELUCID_EAST_BRIDGE OPELUCID_NORTH_BRIDGE OPELUCID_UPPER_EAST_BRIDGE].freeze
  PLATES=[[12,29],[22,26],[26,16]].freeze
  GAPS=[[[14,29],[15,29],[16,29]],[[22,22],[22,23],[22,24]],[[28,16],[29,16],[30,16]]].freeze
  def self.press(index)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=PLATES.fetch(index)
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    ev=state.fetch("field_events")
    marks=ev.fetch("UNOVA",[])
    return false unless MARKS.first(index).all? { |old| marks.include?(old) } && !marks.include?(MARKS.fetch(index))
    ev["UNOVA"]=marks+[MARKS.fetch(index)]
    $game_map.unova_qa_move_dragon_bridge(index)
    true
  end
  module Geometry
    def unova_qa_move_dragon_bridge(index)
      return unless map_id==BlueUnovaOpelucidBridge::MID
      BlueUnovaOpelucidBridge::GAPS.fetch(index).each { |x,y| @map.data[x,y,1]=0 }
    end
  end
end
Game_Map.prepend(BlueUnovaOpelucidBridge::Geometry)

module BlueUnovaWhiteIrisQA
  TYPE=:UNOVA_QA_KANTO_IRIS
  ITEM=:UNOVA_QA_TM_DRAGONTAIL
  STAND=[36,14].freeze
  WON="WHITE_IRIS_BW1_DEFEATED".freeze
  PAID="WHITE_IRIS_BW1_DRAGON_TAIL_PAID".freeze
  def self.team
    trainer=NPCTrainer.new("Iris",TYPE)
    trainer.party.replace(BlueUnovaIrisBW1::PARTY.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |name| Pokemon::Move.new(name) })
      mon
    end)
    trainer
  end
  def self.interact
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4042 || !$game_player ||
      [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8 || !$player ||
      $player.able_pokemon_count<1
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    f=state.fetch("field_events")
    marks=f.fetch("UNOVA",[])
    return false unless BlueUnovaOpelucidBridge::MARKS.all? { |m| marks.include?(m) } && !marks.include?(PAID)
    @busy=true
    begin
      unless marks.include?(WON)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(team)==1
        marks=marks+[WON]
        f["UNOVA"]=marks
      end
      return false unless $bag.add_all(ITEM,1)
      BlueRegions.award(state,"UNOVA","LEGEND")
      f["UNOVA"]=marks+[PAID]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaOpelucidBridgeQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaOpelucidBridge
  TARGETS=[[18,29],[22,20],[32,16]].freeze
  def self.trigger(i)
    entry={"source"=>4042,"event"=>i+1,"threshold"=>E::PLATES.fetch(i)}
    QA.start_door(entry)
    e=QA.start_interpreter(i+1)
    limit=System.uptime+4
    while e.running?
      e.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"switch forced a teleport or stalled")
      Graphics.update if e.running?
    end
  end
  def self.unreachable(target)
    begin
      QA.path_to(target)
      raise "a closed bridge can be walked around"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
  end
  GYM_IN={"source"=>4041,"event"=>1,"threshold"=>[32,9],"destination"=>4042,"arrival"=>[8,33]}.freeze
  GYM_OUT={"source"=>4042,"event"=>5,"threshold"=>[8,35],"destination"=>4041,"arrival"=>[32,10]}.freeze
  ROUTE_IN={"source"=>4041,"event"=>2,"threshold"=>[23,0],"destination"=>4055,"arrival"=>[24,34]}.freeze
  ROUTE_OUT={"source"=>4055,"event"=>1,"threshold"=>[24,35],"destination"=>4041,"arrival"=>[23,1]}.freeze
  def self.drain(id)
    it=QA.start_interpreter(id)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"unexpected story transfer")
      Graphics.update if it.running?
    end
  end
  def self.face_juniper
    QA.path_to([28,13]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"Juniper could not be faced after Iris")
    drain(3)
  end
  def self.face_iris
    QA.path_to(BlueUnovaWhiteIrisQA::STAND).each { |step| QA.step(step) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(4).starting,"White Iris cannot be faced")
    it=QA.start_interpreter(4)
    max=System.uptime+120
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Iris battle triggered transfer or timed out")
      Graphics.update if it.running?
    end
  end
  def self.rows(trainer)
    trainer.party.map { |pkmn| [pkmn.species,pkmn.level,pkmn.gender,pkmn.ability_id,pkmn.item_id,pkmn.moves.map(&:id)] }
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-opelucid-bridge-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-opelucid-bridge-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4041,4042,4055].all? { |n| infos.key?(n) } && ![4040,4045,4054,4074].any? { |id| infos.key?(id) },
       "Opelucid bridge suite mounted unrelated maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4041,34,12]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"Freeze antecedent unavailable")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    gift=BlueUnovaJuniperAfterIris
    old_master=$bag.quantity(gift::ITEM)
    face_juniper
    QA.require!($bag.quantity(gift::ITEM)==old_master && flags["UNOVA"].empty?,"Master Ball appeared before Iris")
    g1=QA.cross(scene,GYM_IN)
    unreachable(TARGETS.first)
    state["current"]="KANTO"
    trigger(0)
    QA.require!(flags["UNOVA"].empty?,"switch borrowed progression from another region")
    unreachable(TARGETS.first)
    QA.step(4)
    state["current"]="UNOVA"
    visited=[]
    TARGETS.each_with_index do |target,i|
      unreachable(target)
      trigger(i)
      QA.require!(flags["UNOVA"]==E::MARKS.first(i+1),"switch did not open only its intended gap")
      QA.path_to(target).each { |step| QA.step(step); visited<<QA.position.drop(1) }
    end
    QA.require!((E::GAPS.flatten(1)-visited).empty? && QA.position==[4042,32,16] &&
      !BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND"),"a bridge was bypassed or gave a badge")
    iris=BlueUnovaWhiteIrisQA
    GameData::TrainerType.register({id:iris::TYPE,real_name:"Iris QA",gender:1,base_money:0,skill_level:32})
    QA.require!(rows(iris.team)==BlueUnovaIrisBW1::PARTY,"exact White party did not compile")
    stock=-> { %i[TM82 TM082 TM044].map { |id| it=GameData::Item.get(id);[it.move,it.field_use,$bag.quantity(id)] } }
    item_state=stock.call
    QA.require!(item_state.map { |it| it.first(2) }==[[:SLEEPTALK,5],[:THUNDERWAVE,5],[:DRAGONTAIL,5]] &&
      !GameData::Item.exists?(iris::ITEM),"unexpected stock Dragon Tail mapping")
    GameData::Item.register({id:iris::ITEM,real_name:"TM de Unova - Dragon Tail",pocket:9,price:0,
      field_use:3,move: :DRAGONTAIL,consumable:false,real_description:"TM regional de QA."})
    combat=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @checks=(@checks || 0)+1
        raise "stalled battle" if @checks>16
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){combat.new} })
    $blue_iris_decisions=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        t=args.fetch(0)
        raise "wrong White BW1 Iris" unless t.name=="Iris" && BlueUnovaOpelucidBridgeQA.rows(t)==BlueUnovaIrisBW1::PARTY
        result=super
        $blue_iris_decisions<<result
        result
      end
    end)
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,count=1)
        return false if item==BlueUnovaWhiteIrisQA::ITEM && $blue_iris_refuse_tm
        super
      end
    end)
    emeralds=BlueRegions.crystal_total(state,0)
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    face_iris
    QA.require!($blue_iris_decisions==[2] && flags["UNOVA"]==E::MARKS &&
      BlueRegions.crystal_total(state,0)==emeralds,"losing to Iris gave progress")
    good=Pokemon.new(:LAPRAS,95)
    good.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([good])
    $blue_iris_refuse_tm=true
    face_iris
    QA.require!($blue_iris_decisions==[2,1] && flags["UNOVA"]==E::MARKS+[iris::WON] &&
      !BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND") && $bag.quantity(iris::ITEM)==0,
      "full bag lost Iris victory or awarded early")
    $blue_iris_refuse_tm=false
    face_iris
    face_iris
    QA.require!($blue_iris_decisions==[2,1] && flags["UNOVA"]==E::MARKS+[iris::WON,iris::PAID] &&
      BlueRegions.local_achievements(state,"UNOVA").count("LEGEND")==1 && $bag.quantity(iris::ITEM)==1 &&
      BlueRegions.crystal_total(state,0)==emeralds+1 && stock.call==item_state,"Iris reward duplicated or corrupted stock")
    QA.path_to([8,33]).each { |step| QA.step(step) }
    QA.require!(QA.position==[4042,8,33] && Dir.empty?(saves),"Iris gym had no dry return")
    g2=QA.cross(scene,GYM_OUT)
    QA.start_door(ROUTE_IN)
    drain(2)
    QA.require!(QA.position==[4041,23,0] && $bag.quantity(gift::ITEM)==old_master,"northern gate skipped Juniper")
    QA.step(2)
    face_juniper
    face_juniper
    QA.require!(flags["UNOVA"]==E::MARKS+[iris::WON,iris::PAID,gift::PAID] && $bag.quantity(gift::ITEM)==old_master+1,
      "Juniper lost the earned badge or duplicated the Master Ball")
    r1=QA.cross(scene,ROUTE_IN)
    QA.path_to([29,17]).each { |d| QA.step(d) }
    QA.require!([2,4,6,8].none? { |d| $game_map.passableStrict?(40,0,d) },"Victory Road opened before the rival and gates")
    r2=QA.cross(scene,ROUTE_OUT)
    QA.require!([g1,g2,r1,r2].all? { |row| row.fetch("steps")>0 } && QA.position==[4041,23,1] &&
      $PokemonGlobal.blue_regions.equal?(state) && Dir.empty?(saves),"composed route lost state or failed to return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:9|2:1|1:1:1|1:4|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaOpelucidBridgeQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaOpelucidBridgeQANoModal)
  PluginManager.runPlugins
  BlueUnovaOpelucidBridgeQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
