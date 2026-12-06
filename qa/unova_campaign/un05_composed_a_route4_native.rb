module BlueUnovaUN05ComposedA
  QA=BlueMapIDComposedQA
  B=BlueUnovaR4Bianca
  C=BlueUnovaR4Cheren
  J=BlueUnovaNimbasaJuniper
  EDGES=[
    {"source"=>4010,"event"=>1,"threshold"=>[22,0],"destination"=>4049,"arrival"=>[21,38]},
    {"source"=>4049,"event"=>4,"threshold"=>[21,0],"destination"=>4038,"arrival"=>[21,36]},
    {"source"=>4038,"event"=>1,"threshold"=>[21,37],"destination"=>4049,"arrival"=>[21,1]},
    {"source"=>4049,"event"=>1,"threshold"=>[21,39],"destination"=>4010,"arrival"=>[22,1]}
  ].freeze

  def self.blocked(edge)
    QA.start_door(edge)
    i=QA.start_interpreter(edge.fetch("event"))
    until_at=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"gate advanced without earned stamp")
      Graphics.update if i.running?
    end
  end

  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"quest action didn't start")
    i=QA.start_interpreter(id)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"quest action stalled")
      Graphics.update if i.running?
    end
  end

  def self.party(strong)
    if strong
      mon=Pokemon.new(:LAPRAS,95)
      mon.moves.replace([Pokemon::Move.new(:SURF)])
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
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-un05a-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-un05a-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4010,4038,4049].all? { |id| infos.key?(id) } &&
      ![4015,4039,4040,4050,4065].any? { |id| infos.key?(id) },"wrong composed map scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4010,22,2]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [B::TYPE,C::TYPE].each_with_index do |type,i|
      GameData::TrainerType.register({id:type,real_name:"Route 4 QA",gender:1-i,base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(type)
    end
    cls=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Route 4 test fight exceeded turn guard" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { cls.new }
    end)
    $blue_un05a_results=[]
    $blue_un05a_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        npc=args.fetch(0)
        case npc.name
        when "Bianca" then who=:bianca
        when "Cheren" then who=:cheren
        else raise "unexpected rival"
        end
        rows=npc.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
        raise "wrong BW1 team" unless rows==BlueUnovaRoute4Rivals.party(who,:SNIVY)
        result=super
        $blue_un05a_results<<[who,result]
        result
      end
    end)
    def BlueUnovaNimbasaJuniper.pbMessage(line); $blue_un05a_lines<<line; end
    s=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=s
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    events=s.fetch("field_events")
    before=%w[CASTELIA_MUNNA_RETURNED CASTELIA_BURGH_DEFEATED]
    events["UNOVA"]=before.dup
    QA.require!(BlueRegions.award(s,"UNOVA","INSECT") && $bag.add_all(J::ITEM,2),"could not prepare prior Castelia milestone")
    blocked(EDGES[0])
    party(false)
    talk(2,B::STAND)
    QA.require!(events["UNOVA"]==before && $blue_un05a_results==[[:bianca,2]],"Bianca defeat advanced")
    party(true)
    talk(2,B::STAND)
    QA.require!(events["UNOVA"]==before+[B::DONE],"Bianca did not open north gate")
    witnesses=[QA.cross(scene,EDGES[0])]
    talk(3,J::STAND)
    QA.require!($bag.quantity(J::ITEM)==2,"Juniper paid before Cheren")
    party(false)
    talk(2,C::STAND)
    QA.require!(events["UNOVA"]==before+[B::DONE] && $blue_un05a_results.last==[:cheren,2],"Cheren defeat advanced")
    party(true)
    talk(2,C::STAND)
    QA.require!(events["UNOVA"]==before+[B::DONE,C::DONE],"Cheren mark didn't follow Bianca")
    blocked(EDGES[1])
    talk(3,J::STAND)
    talk(3,J::STAND)
    QA.require!(events["UNOVA"]==before+[B::DONE,C::DONE,J::DONE] && $bag.quantity(J::ITEM)==12 &&
      $blue_un05a_lines.size==1,"Juniper's original ball award missing or duplicated")
    witnesses<<QA.cross(scene,EDGES[1])
    QA.require!([2,4,6,8].none? { |d| $game_map.passableStrict?(0,13,d) },"Route 5 open during Part A")
    witnesses<<QA.cross(scene,EDGES[2])
    QA.require!([2,4,6,8].none? { |d| $game_map.passableStrict?(0,18,d) },"Desert Resort open during Part A")
    witnesses<<QA.cross(scene,EDGES[3])
    QA.require!(witnesses.length==4 && QA.position==[4010,22,1] &&
      $blue_un05a_results==[[:bianca,2],[:bianca,1],[:cheren,2],[:cheren,1]] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"wrong composed receipt or unexpected save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2:1|4|10|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaUN05ANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaUN05ANoModal)
  PluginManager.runPlugins
  BlueUnovaUN05ComposedA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
