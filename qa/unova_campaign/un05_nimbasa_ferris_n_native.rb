module BlueUnovaNimbasaFerrisNQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNimbasaFerrisN

  def self.breadcrumb(text)
    File.open(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"trace.txt"),"ab") { |f| f.puts("#{System.uptime}: #{text}") }
  end

  def self.talk(id,point)
    breadcrumb("path to actor #{id} from #{QA.position.inspect}")
    QA.path_to(point).each { |direction| QA.step(direction) }
    $game_player.turn_up
    QA.require!(QA.position==[4038,*point] && $game_player.direction==8,"not facing assigned actor from the approach tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"route action did not start")
    breadcrumb("actor #{id} facing and starting")
    interpreter=QA.start_interpreter(id)
    breadcrumb("actor #{id} interpreter ready")
    deadline=System.uptime+100
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or battle timeout")
      Graphics.update if interpreter.running?
    end
    breadcrumb("actor #{id} finished")
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-ferris-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-ferris-regions.rb",Dir.pwd)
    breadcrumb("before game initialization")
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4038) && ![4010,4011,4035,4039,4040,4044,4050].any? { |n| infos.key?(n) },
                "wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4038,21,36]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    breadcrumb("map and spriteset ready")
    type=EVENT::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"N QA",gender:0,base_money:0,skill_level:32})
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        BlueUnovaNimbasaFerrisNQA.breadcrumb("battle menu turn #{@rounds}; HP #{@battle.battlers.compact.map { |b| [b.species,b.hp] }.inspect}")
        raise "N's Ferris Wheel battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbDisplayConfirmMessage(message); BlueUnovaNimbasaFerrisNQA.breadcrumb("battle confirmation: #{message}"); false; end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_nimbasa_ferris_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong BW1 Ferris Wheel party" unless foe.name=="N" &&
          actual==BlueUnovaNimbasaBW1::PARTIES[:ferris_n] && foe.party.all? { |m| m.item_id.nil? }
        BlueUnovaNimbasaFerrisNQA.breadcrumb("entering native battle with #{foe.party.size} foes")
        decision=super
        BlueUnovaNimbasaFerrisNQA.breadcrumb("native battle decided #{decision}")
        $blue_nimbasa_ferris_results<<decision
        decision
      end
    end)
    $blue_ferris_lines=[]
    def BlueUnovaNimbasaFerrisN.pbMessage(line); $blue_ferris_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","INSECT"),"Insect fixture unavailable")
    events=state.fetch("field_events")
    marks=[EVENT::ARRIVED,EVENT::RESCUE]
    events["UNOVA"]=marks.dup
    $player.party.replace([Pokemon.new(:SNIVY,20)])
    talk(1,[34,25])
    QA.require!($blue_ferris_lines.empty?,"reveal before bicycle cue")
    marks<<EVENT::BIKE
    events["UNOVA"]=marks.dup
    talk(2,[37,25])
    state["current"]="KANTO"
    talk(1,[34,25])
    QA.require!($blue_ferris_lines.empty? && $blue_nimbasa_ferris_results.empty?,"fight before reveal or borrowed region")
    state["current"]="UNOVA"
    talk(1,[34,25])
    QA.require!($blue_ferris_lines==EVENT::LINES && events["UNOVA"]==marks+[EVENT::REVEAL],"reveal missing")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk(2,[37,25])
    QA.require!($blue_nimbasa_ferris_results==[2] && events["UNOVA"]==marks+[EVENT::REVEAL],"loss advanced N")
    strong=Pokemon.new(:LAPRAS,95)
    strong.moves.replace([Pokemon::Move.new(:SURF)])
    $player.party.replace([strong])
    talk(2,[37,25])
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(1,[34,25])
    talk(2,[37,25])
    QA.require!($blue_nimbasa_ferris_results==[2,1] && $blue_ferris_lines==EVENT::LINES &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==marks+[EVENT::REVEAL,EVENT::WON] &&
      Dir.empty?(saves) && [2,4,6,8].none? { |d| $game_map.passableStrict?(0,13,d) },
      "N or story repeated, save written or Route 5 opened")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2:3")
  ensure
    scene.dispose if scene
  end
end

begin
  BlueUnovaNimbasaFerrisNQA.breadcrumb("QA runtime entered")
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaFerrisNNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaFerrisNNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaFerrisNQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
