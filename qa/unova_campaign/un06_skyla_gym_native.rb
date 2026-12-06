module BlueUnovaSkylaGymQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaSkylaGym
  IN={"source"=>4032,"event"=>1,"threshold"=>[34,8],"destination"=>4033,"arrival"=>[7,36]}.freeze
  OUT={"source"=>4033,"event"=>1,"threshold"=>[7,37],"destination"=>4032,"arrival"=>[34,9]}.freeze
  CITY_IN=IN
  LAND=[
    [E::LAUNCH.fetch(:cliff),[17,28],[18,28],[7,34]],
    [E::LAUNCH.fetch(:brady),[30,22],[31,22],[17,28]],
    [E::LAUNCH.fetch(:ted),[28,14],[27,14],[30,22]],
    [E::LAUNCH.fetch(:chase),[14,8],[13,8],[28,14]]
  ].freeze
  def self.interact(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"gym control or trainer did not activate")
    QA.start_interpreter(id)
  end

  def self.drain(i)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected lift or battle stall")
      Graphics.update if i.running?
    end
  end

  def self.ride(scene,id,point,to)
    i=interact(id,point)
    deadline=System.uptime+5
    until $game_temp.player_transferring
      i.update
      QA.require!(i.running? && System.uptime<deadline,"lift failed to request a native transfer")
      Graphics.update
    end
    dest=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    QA.require!(dest==[4033,*to],"wrong lift destination")
    scene.transfer_player
    i.update
    QA.require!(QA.position==dest && !$game_temp.player_transferring,"lift transfer did not reach its landing")
  end

  def self.closed
    QA.start_door(CITY_IN)
    drain(QA.start_interpreter(1))
    QA.require!(QA.position==[4032,34,8],"gym opened without the Skyla's invitation")
    QA.step(2)
  end


  def self.rows(npc)
    npc.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  def self.party(win)
    if win
      mon=Pokemon.new(:MAGNEZONE,94)
      mon.moves.replace([Pokemon::Move.new(:THUNDERBOLT)])
    else
      mon=Pokemon.new(:MAGIKARP,2)
      mon.moves.replace([Pokemon::Move.new(:SPLASH)])
      mon.hp=1
    end
    $player.party.replace([mon])
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-skyla-gym-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-skyla-gym-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4032,4033].all? { |id| infos.key?(id) } &&
      ![4012,4014,4040,4052,4069].any? { |id| infos.key?(id) },"unexpected Skyla maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4032,34,11]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [E::SKYLA,E::WORKER,E::PILOT].each_with_index do |type,index|
      GameData::TrainerType.register({id:type,real_name:"Mistralton QA",gender:(index==0 ? 1 : 0),base_money:0,skill_level:32})
    end
    [BlueUnovaSkylaBW1::PARTY,*BlueUnovaSkylaBW1::TRAINERS.values].each do |rows|
      built=E.team("Source QA",E::WORKER,rows)
      QA.require!(self.rows(built)==rows,"a BW1 move, gender or ability did not compile in the engine")
    end
    stock=-> { %i[TM62 TM062 TM014 HM02].map { |id| row=GameData::Item.get(id);[row.move,row.field_use,$bag.quantity(id)] } }
    before_stock=stock.call
    QA.require!(before_stock.map { |slot| slot.first(2) }==[[:BUGBUZZ,5],[:FOULPLAY,5],[:ACROBATICS,5],[:FLY,4]] &&
      !GameData::Item.exists?(E::ITEM),"stock reward aliases changed")
    GameData::Item.register({id:E::ITEM,real_name:"TM de Unova - Acrobatics",pocket:9,price:0,field_use:3,
      move: :ACROBATICS,consumable:false,real_description:"TM regional de QA."})
    cls=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Skyla suite exceeded turn guard" if @rounds>21
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){cls.new}
    end)
    $skyla_qa_battles=[]
    $skyla_qa_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        expected=foe.name=="Skyla" ? BlueUnovaSkylaBW1::PARTY : BlueUnovaSkylaBW1::TRAINERS.fetch(foe.name.downcase.to_sym)
        raise "wrong BW1 Mistralton roster" unless BlueUnovaSkylaGymQA.rows(foe)==expected
        result=super
        $skyla_qa_battles<<[foe.name,result]
        result
      end
    end)
    def BlueUnovaSkylaGym.pbMessage(line); $skyla_qa_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"Quake fixture rejected")
    crystals=BlueRegions.crystal_total(state,0)
    events=state.fetch("field_events")
    events["UNOVA"]=["CELESTIAL_BELL_RUNG"]
    closed
    events["UNOVA"]=[E::INVITED]
    state["current"]="KANTO"
    closed
    state["current"]="UNOVA"
    QA.cross(scene,IN)
    initial=LAND.first[0]
    drain(interact(2,initial))
    QA.require!(QA.position==[4033,*initial],"launch skipped Cliff")
    party(true)
    E::ACTORS.keys.each_with_index do |name,i|
      drain(interact(10+i,E::ACTORS.fetch(name)))
      QA.require!(events["UNOVA"].include?(E.flag(name)),"trainer did not mark valid victory")
      ride(scene,2+i,LAND[i][0],LAND[i][1]) if i<4
    end
    before=events["UNOVA"].dup
    party(false)
    drain(interact(15,E::STAND))
    QA.require!($skyla_qa_battles.last==["Skyla",2] && events["UNOVA"]==before &&
      BlueRegions.crystal_total(state,0)==crystals && $bag.quantity(E::ITEM)==0,"Skyla loss awarded progress")
    party(true)
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaSkylaGym::ITEM && $skyla_qa_refuse_tm
        super
      end
    end)
    $skyla_qa_refuse_tm=true
    drain(interact(15,E::STAND))
    QA.require!($skyla_qa_battles.last==["Skyla",1] && events["UNOVA"]==before+[E::WON] && $bag.quantity(E::ITEM)==0,
      "pending TM wasn't kept separate")
    $skyla_qa_refuse_tm=false
    drain(interact(15,E::STAND))
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    drain(interact(15,E::STAND))
    current=$PokemonGlobal.blue_regions
    QA.require!($skyla_qa_battles==[["Cliff",1],["Brady",1],["Ted",1],["Chase",1],["Arnold",1],["Skyla",2],["Skyla",1]] &&
      BlueRegions.local_achievements(current,"UNOVA").count("JET")==1 && BlueRegions.crystal_total(current,0)==crystals+1 &&
      $bag.quantity(E::ITEM)==1 && $skyla_qa_lines.length==1 && stock.call==before_stock &&
      current.fetch("field_events").fetch("UNOVA")==before+[E::WON,E::PAID],
      "duplicated or missing Jet, emerald, Acrobatics, or stock changed")
    current.fetch("field_events")["UNOVA"]=[]
    LAND.reverse_each.with_index { |range,i| ride(scene,9-i,range[2],range[3]) }
    QA.cross(scene,OUT)
    QA.require!(QA.position==[4032,34,9] && (Dir.children(saves)-["Game.rxdata"]).empty?,
      "unsafe hangar return or unexpected save files")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n5:2:1|8|2|1:1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaSkylaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaSkylaNoModal)
  PluginManager.runPlugins
  BlueUnovaSkylaGymQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
