module BlueUnovaRoamProof
  Q=BlueMapIDComposedQA
  OUT={"source"=>4052,"event"=>1,"threshold"=>[0,24],"destination"=>4032,"arrival"=>[41,18]}.freeze
  BACK={"source"=>4032,"event"=>1,"threshold"=>[42,18],"destination"=>4052,"arrival"=>[1,24]}.freeze
  GRAPH={4052=>[4032],4032=>[4052]}.freeze
  def self.slot(dir)
    save=File.realpath(File.join(dir,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save.freeze)
    Game.initialize
    Game.set_up_system
    save
  end

  def self.fixture
    saved=Settings.const_get(:ROAMING_SPECIES)
    Settings.send(:remove_const,:ROAMING_SPECIES)
    Settings.const_set(:ROAMING_SPECIES,[*saved,[:THUNDURUS,40,0,1,nil,GRAPH]].freeze)
    saved
  end

  def self.owned
    $player.party.count { |mon| mon.species==:THUNDURUS }+
      (0...$PokemonStorage.maxBoxes).sum { |b| (0...$PokemonStorage.maxPokemon(b)).count { |s|
        pm=$PokemonStorage[b,s]
        pm && pm.species==:THUNDURUS
      } }
  end

  def self.prove(dir)
    save=slot(dir)
    maps=load_data("Data/MapInfos.rxdata")
    Q.require!(maps.size==209 && [4032,4052].all? { |n| maps.key?(n) } && !maps.key?(4002),
      "wrong isolated roamer maps")
    [4032,4052].each { |id| GameData::MapMetadata.register({id:id,real_name:"Unova QA #{id}",outdoor_map:true,town_map_position:[0,0,0]}) }
    GameData::Encounter.register({id:[4052,0],map:4052,version:0,step_chances:{Land:100},
      types:{Land:[[100,:PIDOVE,5,5]]}})
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4052,5,24]
    Game.start_new
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    original=fixture
    index=original.size
    $PokemonGlobal.roamPosition||={}
    $PokemonGlobal.roamPokemon||=[]
    $PokemonGlobal.roamPosition[index]=4052
    srand(911)
    changes=0
    complete=false
    5.times do
      out=Q.cross(scene,OUT)
      left=$PokemonGlobal.roamPosition[index]
      back=Q.cross(scene,BACK)
      right=$PokemonGlobal.roamPosition[index]
      changes+=2
      Q.require!([out,back].all? { |step| step.fetch("steps")>0 } && GRAPH.key?(left) && GRAPH.key?(right),
        "stock on-enter-map left the scoped roaming area")
      complete=(left==4032 && right==4052)
      break if complete
    end
    Q.require!(complete,"stock roaming did not follow the two reciprocal map changes")
    $player.party.replace([Pokemon.new(:MEWTWO,100)])
    $PokemonSystem.givenicknames=1 if $PokemonSystem.respond_to?(:givenicknames=)
    $player.has_pokedex=false if $player.respond_to?(:has_pokedex=)
    $game_player.moveto(13,24)
    $PokemonEncounters.setup(4052)
    $PokemonEncounters.define_singleton_method(:encounter_type) { :Land }
    Q.require!($bag.add_all(:MASTERBALL,1),"native capture item missing")
    kind=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*); 1; end
      def pbItemMenu(*)
        adapter=Object.new
        def adapter.pbDisplay(*); end
        def adapter.pbConfirm(*); false; end
        raise "no native Master Ball on roamer" unless yield(:MASTERBALL,4,1,-1,adapter)
        true
      end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){kind.new} })
    draw=nil
    20.times do
      pair=[:PIDOVE,5]
      $game_temp.encounter_type=:Land
      EventHandlers.trigger(:on_wild_species_chosen,pair)
      if pair==[:THUNDURUS,40] && $game_temp.roamer_index_for_encounter==index
        draw=pair
        break
      end
    end
    Q.require!(draw,"stock roaming species hook did not select Thundurus")
    battle=WildBattle.start(*draw,can_override:true)
    Q.require!(battle && $PokemonGlobal.roamPokemonCaught[index]==true && $PokemonGlobal.roamPokemon[index]==true &&
      owned==1,"roaming battle result #{battle.inspect}, caught=#{$PokemonGlobal.roamPokemonCaught[index].inspect}, owned=#{owned}")
    $PokemonGlobal.roamedAlready=false
    20.times do
      pair=[:PIDOVE,5]
      $game_temp.encounter_type=:Land
      EventHandlers.trigger(:on_wild_species_chosen,pair)
      Q.require!(pair.first!=:THUNDURUS,"caught Thundurus roamed again")
    end
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==save && !File.exist?(file) &&
      Game.save("File A",safe:true),"unsafe roaming slot")
    File.binwrite(File.join(dir,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1|#{changes}|1|1|0")
  ensure
    scene.dispose if scene
  end

  def self.cold(dir)
    save=slot(dir)
    idx=fixture.size
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==save && File.file?(file) && !File.symlink?(file),"wrong rover slot")
    value=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(value),"invalid native roamer file")
    SaveData.mark_values_as_unloaded
    Game.load(value)
    Q.require!(owned==1 && $PokemonGlobal.roamPokemonCaught[idx]==true && $PokemonGlobal.roamPokemon[idx]==true,
      "native roaming capture did not persist")
    File.binwrite(File.join(dir,"cold.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1|0")
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoamNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoamNoModal)
  PluginManager.runPlugins
  profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
  if ENV["BLUE_UNOVA_ROAM_RELOAD"]=="1"
    BlueUnovaRoamProof.cold(profile)
  else
    BlueUnovaRoamProof.prove(profile)
  end
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
