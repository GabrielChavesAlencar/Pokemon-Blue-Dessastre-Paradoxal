module BlueUnovaChargestoneExitQA
  QA=BlueMapIDComposedQA
  N=BlueUnovaChargestoneExit
  IN={"source"=>4014,"event"=>1,"threshold"=>[19,0],"destination"=>4032,"arrival"=>[21,33]}.freeze
  OUT={"source"=>4032,"event"=>1,"threshold"=>[21,34],"destination"=>4014,"arrival"=>[19,1]}.freeze
  def self.interact(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"couldn't face the BW1 exit actor")
    run(id)
  end
  def self.run(id)
    i=QA.start_interpreter(id)
    until_at=System.uptime+120
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"exit actor unexpectedly transferred or stalled")
      Graphics.update if i.running?
    end
  end
  def self.closed
    QA.start_door(IN)
    run(1)
    QA.require!(QA.position==[4014,19,0],"early Mistralton transition")
    QA.step(2)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-chargestone-exit-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-chargestone-exit-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4014,4032].all? { |id| infos.key?(id) } &&
      ![4012,4033,4040,4051,4052,4069].any? { |id| infos.key?(id) },"exit test exceeded map scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4014,19,7]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare Quake")
    flags=state.fetch("field_events")
    flags["UNOVA"]=N::REQUIRED.dup
    GameData::TrainerType.register({id:N::TYPE,real_name:"N QA",gender:0,base_money:0,skill_level:32})
    bs=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Chargestone N took too many test turns" if @rounds>16
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){bs.new}
    end)
    $blue_unova_nexit_results=[]
    $blue_unova_nexit_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        npc=args.fetch(0)
        rows=npc.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
        raise "N has the wrong location/version team" unless npc.name=="N" && rows==BlueUnovaChargestoneBW1::PARTY
        outcome=super
        $blue_unova_nexit_results<<outcome
        outcome
      end
    end)
    def BlueUnovaChargestoneExit.pbMessage(line); $blue_unova_nexit_lines<<line; end
    $player.party.replace([Pokemon.new(:LAPRAS,94)])
    interact(2,N::STAND)
    QA.require!($blue_unova_nexit_results.empty?,"late battle started before lower route")
    closed
    flags["UNOVA"] += [N::LOWER_ROUTE]
    interact(3,N::TALK_STAND)
    QA.require!($blue_unova_nexit_lines.empty?,"post-battle dialogue played before the battle")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    interact(2,N::STAND)
    QA.require!($blue_unova_nexit_results==[2] && !flags["UNOVA"].include?(N::WON),"N defeat advanced exit")
    good=Pokemon.new(:LAPRAS,96)
    good.moves.replace([Pokemon::Move.new(:SURF)])
    $player.party.replace([good])
    interact(2,N::STAND)
    QA.require!($blue_unova_nexit_results==[2,1] && flags["UNOVA"].include?(N::WON),"N's win missing")
    closed
    interact(3,N::TALK_STAND)
    interact(3,N::TALK_STAND)
    QA.require!($blue_unova_nexit_lines==N::LINES && flags["UNOVA"].include?(N::AFTER),
      "post-battle scene was missing or repeated")
    first=QA.cross(scene,IN)
    QA.require!(QA.position==[4032,21,33] && !flags["UNOVA"].include?(N::ARRIVED),"arrival was stamped before meeting Cedric")
    interact(2,N::CITY_STAND)
    interact(2,N::CITY_STAND)
    QA.require!($blue_unova_nexit_lines==N::LINES+[N::CEDRIC] && flags["UNOVA"].count(N::ARRIVED)==1 &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(43,18,d) },
      "Cedric repeated or Route 7 opened without its separate gate")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    $PokemonGlobal.blue_regions.fetch("field_events")["UNOVA"]=[]
    last=QA.cross(scene,OUT)
    QA.require!(first.fetch("steps")>0 && last.fetch("steps")>0 && QA.position==[4014,19,1] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"unsafe return from city")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1|4|3|2|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaChargestoneExitNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaChargestoneExitNoModal)
  PluginManager.runPlugins
  BlueUnovaChargestoneExitQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
