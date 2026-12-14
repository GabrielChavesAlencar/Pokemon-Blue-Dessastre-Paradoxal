# One disposable profile; previous setup is staged, never the two gate victories.
module BlueUnovaOpeningStriatonQA
  QA=BlueMapIDComposedQA
  GO={"source"=>4047,"event"=>4,"threshold"=>[51,0],"destination"=>4066,"arrival"=>[53,25]}.freeze
  BACK={"source"=>4066,"event"=>2,"threshold"=>[53,26],"destination"=>4047,"arrival"=>[51,1]}.freeze
  GYM={"source"=>4066,"event"=>1,"threshold"=>[54,10],"destination"=>4067,"arrival"=>[8,30]}.freeze
  PLAZA={"source"=>4067,"event"=>10,"threshold"=>[8,31],"destination"=>4066,"arrival"=>[54,11]}.freeze

  def self.deny
    QA.start_door(GO)
    QA.finish_interaction(GO.fetch("event"))
    QA.require!(QA.position==[4047,51,0] && !$game_temp.player_transferring,
                "An incomplete antecedent transferred into Striaton")
    QA.step(2)
    QA.require!(QA.position==[4047,51,1],"Denied gate trapped the player")
  end

  def self.pages(scene,ivar,count)
    sets=scene.instance_variable_get(:@spritesets)
    active=sets.values.find { |ss| ss.instance_variable_get(ivar) }
    pages=active && active.instance_variable_get(ivar)
    QA.require!(pages && pages.size==count &&
      pages.all? { |s,_,_| !s.disposed? && s.bitmap },"An approved raster failed to mount")
  end


  ACC_IN={"source"=>4005,"event"=>3,"threshold"=>[0,11],"destination"=>4047,"arrival"=>[23,40]}.freeze
  ACC_OUT={"source"=>4047,"event"=>1,"threshold"=>[24,40],"destination"=>4005,"arrival"=>[1,11]}.freeze

  def self.progress(profile,label)
    File.open(File.join(profile,"stage.txt"),"ab") { |f| f.puts(label) }
  end

  def self.physical_actor(id, approach)
    QA.path_to(approach).each { |d| QA.step(d) }
    $game_player.turn_up
    QA.require!($game_player.check_event_trigger_there([0]) && $game_map.events.fetch(id).starting,
      "Action did not start the expected actor: #{id}")
    runner=QA.start_interpreter(id)
    deadline=System.uptime+90
    while runner.running?
      runner.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Battle did not finish on its map")
      Graphics.update if runner.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    progress(profile,"initialize Game before New Game")
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==217 && [4002,4004,4005,4047,4066,4067].all? { |id| infos.key?(id) } &&
      ![4040,4048,4018].any? { |id| infos.key?(id) },"Unexpected candidate index")
    spawn,links=BLUE_UNOVA_OPENING_CONFIG
    doors=links.map { |r| %w[source event threshold destination arrival].zip(r).to_h }
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4002,*spawn]
    progress(profile,"New Game at Nuvema")
    Game.start_new
    $game_system.encounter_disabled=true
    $player.has_running_shoes=false
    scene=Scene_Map.new
    $scene=scene
    progress(profile,"create initial sprites")
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4002,*spawn],"Wrong Nuvema spawn")
    n=BlueUnovaFirstN::DONE
    b=BlueUnovaRoute2Bianca::DONE
    shoes=BlueUnovaRoute2Shoes::DONE
    record={BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY",
      BlueUnovaMomXtransceiver::DONE=>true,BlueUnovaPlasmaSpeech::DONE=>true}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,record)
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Opening battle timed out" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "Move refused" unless block_given? && yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    type=BlueUnovaRoute2Bianca::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"Rival QA",gender:1,base_money:0,skill_level:32})
    end
    $blue_unova_gate_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        wanted={"N"=>[[:PURRLOIN,7,[:SCRATCH,:GROWL]]],
          "Bianca"=>[[:LILLIPUP,6,[:LEER,:TACKLE,:ODORSLEUTH]],[:OSHAWOTT,7,[:TACKLE,:TAILWHIP,:WATERGUN]]]}
        actual=foe.party.map { |mon| [mon.species,mon.level,mon.moves.map(&:id)] }
        raise "Wrong BW1 team" unless actual==wanted.fetch(foe.name)
        raise "Wrong N Purrloin" if foe.name=="N" && foe.party.first.gender!=0
        decision=super
        $blue_unova_gate_results<<[foe.name,decision]
        decision
      end
    end)
    def BlueUnovaFirstN.pbMessage(*); end
    def BlueUnovaRoute2Bianca.pbMessage(*); end
    def BlueUnovaRoute2Shoes.pbMessage(*); end
    weak=-> do
      mon=Pokemon.new(:MAGIKARP,2)
      mon.moves.replace([Pokemon::Move.new(:SPLASH)])
      mon.hp=1
      mon
    end
    strong=->(species) do
      mon=Pokemon.new(species,50)
      mon.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      mon
    end
    progress(profile,"Nuvema via Route 1 to Accumula")
    walked=doors.first(2).map do |d|
      progress(profile,"outbound #{d.values_at(\"source\",\"destination\").join(\"->\")}")
      QA.cross(scene,d)
    end
    pages(scene,:@unova_qa_chunks,9)
    QA.start_door(ACC_IN)
    QA.finish_interaction(3)
    QA.require!(QA.position==[4005,0,11],"Route 2 opened before battle")
    progress(profile,"N loss/retry")
    $player.party.replace([weak.call])
    progress(profile,"N loss battle")
    physical_actor(6,[16,16])
    QA.require!($blue_unova_gate_results==[["N",2]] && !record.key?(n),"N loss granted access")
    QA.start_door(ACC_IN)
    QA.finish_interaction(3)
    QA.require!(QA.position==[4005,0,11],"Defeat opened Route 2")
    progress(profile,"N revenge battle")
    $player.party.replace([strong.call(:MACHOP)])
    physical_actor(6,[16,16])
    QA.require!($blue_unova_gate_results.last==["N",1] && record[n],"Native N victory missing")
    progress(profile,"N cleared, enter Route 2")
    walked<<QA.cross(scene,ACC_IN)
    pages(scene,:@unova_route2_qa_chunks,16)
    QA.require!(!$player.has_running_shoes && !record.key?(shoes),"Shoes seeded")
    QA.path_to([22,40]).each { |d| QA.step(d) }
    QA.require!($game_map.events.fetch(2).starting,"Shoes did not start by touch")
    QA.finish_interaction(2)
    QA.require!($player.has_running_shoes && record[shoes] && !BlueUnovaRoute2Shoes.play,"Shoes not unique")
    progress(profile,"Bianca loss/retry and Striaton")
    $player.party.replace([weak.call])
    physical_actor(3,[51,4])
    QA.require!($blue_unova_gate_results.last==["Bianca",2] && !record.key?(b),"Bianca loss granted access")
    deny
    progress(profile,"Bianca revenge battle")
    $player.party.replace([strong.call(:SNIVY)])
    physical_actor(3,[51,4])
    QA.require!($blue_unova_gate_results==[["N",2],["N",1],["Bianca",2],["Bianca",1]] &&
      record[n] && record[b],"Actual victories missing")
    progress(profile,"Bianca cleared, enter Striaton")
    walked<<QA.cross(scene,GO)
    pages(scene,:@unova_qa_chunks4066,10)
    scene.dispose
    scene=nil
    QA.require!(QA.reload_here==[4066,53,25] && $player.has_running_shoes &&
      [n,b,shoes].all? { |k| BlueUnovaBiancaScene.progress[k]==true },"Save reopen lost the opening state")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    progress(profile,"reopen passed, enter gym")
    walked<<QA.cross(scene,GYM)
    pages(scene,:@unova_qa_chunks4067,4)
    walked<<QA.cross(scene,PLAZA)
    QA.path_to([53,25]).each { |d| QA.step(d) }
    progress(profile,"return to Nuvema")
    walked<<QA.cross(scene,BACK)
    walked<<QA.cross(scene,ACC_OUT)
    walked.concat(doors.last(2).map { |d| QA.cross(scene,d) })
    QA.require!(QA.position==[4002,*spawn] && [n,b,shoes].all? { |k| BlueUnovaBiancaScene.progress[k]==true } &&
      Dir.children(saves).any? { |s| s.start_with?("File A.") },"Return lost the opening state")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_APPROVED_OPENING_STRIATON_REAL_GATE_OK",
      "N:2,1;Bianca:2,1","deny:3;reopen:1"]
    walked.each { |p| lines<<[p["from"],*p["to"],p["steps"]].join(",") }
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaApprovedSeamNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaApprovedSeamNoModal)
  PluginManager.runPlugins
  module BlueUnovaUnexpectedPromptQA
    private
    def pbMessage(message,*args,&block)
      raise "Unexpected blocking message during opening QA: #{message.to_s[0,160]}"
    end
  end
  Object.prepend(BlueUnovaUnexpectedPromptQA)
  Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)
  Spriteset_Map.prepend(UnovaApprovedRoute2RasterQA)
  Spriteset_Map.prepend(UnovaGeometry4066RasterQA)
  Spriteset_Map.prepend(UnovaGeometry4067RasterQA)
  BlueUnovaOpeningStriatonQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
