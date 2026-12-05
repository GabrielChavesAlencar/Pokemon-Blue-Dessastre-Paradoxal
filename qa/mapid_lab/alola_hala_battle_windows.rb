# AL01aj: runner-only Hala contact, never loaded by the installed game.
require_relative "alola_seam_iki_diagnose"
require_relative "alola_hau_native_witness"
module AlolaHalaBattleNative
  MARKER="MAPID_ALOLA_AL01AJ_HALA_DISPOSABLE_NATIVE_DUEL_OK"
  BASELINE="MAPID_ALOLA_AL01AJ_HALA_KANTO_BASELINE_OK"
  ID=6000
  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.step(direction, expect, allowed = true)
    before = position
    need(before[0] == ID && !$game_player.through && !$game_temp.player_transferring,
         "native state drift before #{before.inspect}")
    need($game_player.passable?(before[1], before[2], direction) == allowed,
         "unexpected engine passage #{before.inspect}/#{direction}")
    $game_player.move_generic(direction, true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native motion timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    need(position == expect && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "native movement expected #{expect.inspect}, got #{position.inspect}")
    allowed ? @walk += 1 : @blocked += 1
  end

  def self.go_to(x, y)
    while position[1] != x
      direction = position[1] < x ? 6 : 4
      step(direction, [ID, position[1] + (direction == 6 ? 1 : -1), position[2]])
    end
    while position[2] != y
      direction = position[2] < y ? 2 : 8
      step(direction, [ID, position[1], position[2] + (direction == 2 ? 1 : -1)])
    end
  end

  EXPECTED_PARTY=[
    [:MACHOP,15,:GUTS,nil,0,[:KARATECHOP,:REVENGE,:FOCUSENERGY]],
    [:MAKUHITA,15,:THICKFAT,nil,0,[:ARMTHRUST,:SANDATTACK,:FAKEOUT]],
    [:CRABRAWLER,16,:IRONFIST,:FIGHTINIUMZ,0,[:PURSUIT,:POWERUPPUNCH,:LEER]]
  ].freeze

  def self.compile_disposable_trainer(profile, saves, actor)
    root=File.realpath(File.join(profile,"trainer-compile"))
    need(File.dirname(root).downcase==profile.downcase && Dir.empty?(File.join(root,"Data")),
         "expected a fresh nested compiler directory")
    path="PBS/trainers_alola_hala_disposable.txt"
    pbs=File.realpath(File.join(root,path))
    need(File.dirname(pbs).downcase==File.join(root,"PBS").tr("\\","/").downcase &&
         File.file?(pbs) && !File.symlink?(pbs) && actor.character_name=="NPC_FRLG_Gentleman" &&
         position==[ID,14,15] && $game_player.direction==6 &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring, "wrong actor, location or PBS")
    old=GameData::Trainer::DATA.dup
    need(!old.empty? && !GameData::Trainer.exists?(:GENTLEMAN,"Hala QA Melemele",0),
         "unexpected pre-existing trainer record")
    party_before=$player.party.map(&:object_id)
    inventory=Marshal.dump($bag)
    flags=Marshal.dump([$game_switches,$game_variables])
    route=position
    begin
      Dir.chdir(root) do
        Compiler.send(:compile_trainers,path)
        need(File.file?("Data/trainers.dat") && File.size("Data/trainers.dat")>0 &&
             GameData::Trainer::DATA.length==1, "did not compile one actual trainer in isolated output")
        row=GameData::Trainer.get(:GENTLEMAN,"Hala QA Melemele",0)
        @compiled_record=row
        need(row.pokemon.length==3 && row.trainer_type==:GENTLEMAN && row.items==[:ZRING],
             "compiled record differs from source")
        foe=row.to_trainer
        need(foe.instance_of?(NPCTrainer) && foe.trainer_type==:GENTLEMAN && foe.name=="Hala QA Melemele" &&
             foe.items==[:ZRING] && foe.party.length==3,"not a native named NPCTrainer")
        seen=foe.party.map do |pkmn|
          need(pkmn.instance_of?(Pokemon),"not an actual Pokemon instance")
          [pkmn.species,pkmn.level,pkmn.ability&.id,pkmn.item&.id,pkmn.gender,pkmn.moves.map(&:id)]
        end
        need(seen==EXPECTED_PARTY,"actual party differs: #{seen.inspect}")
      end
    ensure
      GameData::Trainer::DATA.replace(old)
    end
    need(GameData::Trainer::DATA.keys==old.keys && old.all? { |k,v| GameData::Trainer::DATA[k].equal?(v) } &&
         !GameData::Trainer.exists?(:GENTLEMAN,"Hala QA Melemele",0) &&
         $player.party.map(&:object_id)==party_before && Marshal.dump($bag)==inventory &&
         Marshal.dump([$game_switches,$game_variables])==flags && position==route &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring && Dir.empty?(saves),
         "trainer proof altered baseline runtime, adventure, bag, party or save")
    3
  end

  CALLBACK="AlolaHalaBattleNative.interaction"
  END_KEY=:blue_al01aj_hala_qa_end
  def self.witness; @witness; end

  def self.register_start(battle)
    party=battle.pbParty(1).compact
    shape=party.map { |p| [p.species,p.level,p.ability&.id,p.item&.id,p.gender,p.moves.map(&:id)] }
    foe=Array(battle.opponent)
    need(@witness && foe.length==1 && foe.first.equal?(@foe) &&
         @foe.trainer_type==:GENTLEMAN && @foe.name=="Hala QA Melemele" &&
         shape==EXPECTED_PARTY && @foe.items.include?(:ZRING) && battle.decision==0 &&
         !BlueStory.story? && !BlueCampaign.active?, "wrong source roster, native scene, mode or scaling")
    @observed_battle=battle
    @witness.started(battle,true)
  end

  def self.choose_move(battle,index)
    foe=battle.battlers.find { |b| b && b.index.odd? && !b.fainted? }
    return :SPLASH if @goal==1 && foe && foe.species==:CRABRAWLER && @z_hits.empty?
    @move
  end

  def self.observe_after_move(battle,user,move,num_hits)
    return unless @witness && @observed_battle.equal?(battle) && user.index.odd?
    return unless user.species==:CRABRAWLER && move.id==:ALLOUTPUMMELING
    need(move.zMove? && num_hits.is_a?(Integer) && num_hits>0 && @z_hits.empty?,
         "expected single genuine Fighting Z-move hit")
    @z_hits << move.id
  end

  module ObservedMove
    def pbEffectsAfterMove(user,targets,move,num_hits)
      ret=super
      AlolaHalaBattleNative.observe_after_move(@battle,user,move,num_hits)
      ret
    end
  end

  module AssistedScene
    def pbStartBattle(battle)
      super
      AlolaHalaBattleNative.register_start(battle)
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbFightMenu(index,*)
      id=AlolaHalaBattleNative.choose_move(@battle,index)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==id }
      AlolaHalaBattleNative.need(slot && (yield slot),"native move selection rejected")
      AlolaHalaBattleNative.witness.command(@battle)
    end
    def pbEndBattle(result)
      AlolaHalaBattleNative.witness.graphical_end(@battle,result,@battle.decision)
      super
    end
  end

  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless AlolaHalaBattleNative.witness
      AlolaHalaBattleNative.need(scene.is_a?(Battle::Scene),"native scene absent")
      scene.extend(AssistedScene)
      scene
    end
  end

  def self.interaction
    ev=pbMapInterpreter.get_self
    need(position==[ID,14,15] && ev.equal?(@qa_actor) &&
         $game_map.events[1].equal?(ev) && ev.character_name=="NPC_FRLG_Gentleman",
         "not the same verified disposable actor")
    return if !@accept || @completed
    need(!$DEBUG && !Input.press?(Input::CTRL) && !$game_temp.waiting_trainer &&
         !BattleCreationHelperMethods.skip_battle? && @compiled_record,"native battle not eligible")
    rules=$game_temp.battle_rules.dup
    need(rules.empty?,"unrelated battle rules already present")
    @foe=@compiled_record.to_trainer
    @witness=AlolaHauNativeWitness::Contract.new
    setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
    need($game_temp.battle_rules["outcomeVar"]==-1 && $game_temp.battle_rules["canLose"].equal?(true),
         "cannot safely isolate native battle results")
    @completed=@witness.returned(TrainerBattle.start_core(@foe))
    @commands=@witness.commands
  ensure
    @witness=nil
    @foe=nil
    @observed_battle=nil
    if rules
      $game_temp.clear_battle_rules
      rules.each { |k,v| $game_temp.battle_rules[k]=v }
    end
  end

  def self.activate_via_contact(scene,event)
    need(position==[ID,14,15] && !pbMapInterpreter.running? && !event.starting,"not at exact encounter contact")
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && event.starting,"native action missed this actor")
    deadline=System.uptime+175
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"scoped contact did not return")
      break unless event.starting || pbMapInterpreter.running?
    end
    need(position==[ID,14,15] && !$game_temp.player_transferring,"unexpected transfer or blackout")
  end

  def self.no_progress
    [Marshal.dump([$game_variables,$game_switches,$game_self_switches]),
     Marshal.dump($bag),$player.money,$player.badges.dup,Marshal.dump($PokemonGlobal.blue_story_wins)]
  end

  def self.exercise_battles(scene,original,saves)
    old_mode=$PokemonGlobal.blue_story_mode
    original_party=$player.party.dup
    base_ev=load_data("Data/Map6000.rxdata").events[1]
    need(base_ev && base_ev.pages[0].list.size==1 && base_ev.pages[0].list[0].code==0,
         "scratch disk event no longer terminal")
    base_ev.pages[0].list=[RPG::EventCommand.new(355,0,[CALLBACK]),RPG::EventCommand.new(0,0,[])]
    @qa_actor=Game_Event.new(ID,base_ev,$game_map)
    $game_map.events[1]=@qa_actor
    $PokemonGlobal.blue_story_mode=:battle
    need(!BlueStory.story? && !BlueCampaign.active?,"verified Battle Mode rules unavailable")
    need(defined?(DexNavMapData) && Settings::DEXNAX_GLOBAL_STORAGE_VARIABLE_ID==44 &&
         respond_to?(:safeAccessDexNav,true),"stock DexNav setup unavailable")
    dex=safeAccessDexNav
    need(dex.instance_of?(DexNavMapData) && !dex.is_active? && !dex.in_battle &&
         dex.active_chain==0 && $game_variables[44].equal?(dex),"neutral DexNav cache missing")
    progress=no_progress
    results=[]
    [1,2].each do |g|
      @goal=g
      @move=g==1 ? :AERIALACE : :SPLASH
      @z_hits=[]
      @accept=false
      @completed=nil
      @commands=0
      ally=Pokemon.new(g==1 ? :SWAMPERT : :ROWLET,g==1 ? 70 : 1)
      ally.moves=(g==1 ? [:AERIALACE,:SPLASH] : [:SPLASH]).map { |m| Pokemon::Move.new(m) }
      $player.party.replace([ally])
      hp=ally.hp
      activate_via_contact(scene,@qa_actor)
      need(@completed.nil? && @commands==0 && ally.hp==hp && no_progress==progress,"decline changed state")
      @accept=true
      activate_via_contact(scene,@qa_actor)
      need(@completed==g && @commands.between?(1,24) && !ally.fainted? &&
           @z_hits.length==(g==1 ? 1 : 0) && no_progress==progress && Dir.empty?(saves),
           "native decision, blackout, Z or no-grant check failed: goal=#{g} result=#{@completed} Z=#{@z_hits.inspect}")
      result=[@completed,@commands,@z_hits.length]
      activate_via_contact(scene,@qa_actor)
      need([@completed,@commands,@z_hits.length]==result && no_progress==progress,"duplicate battle or reward")
      results << result
    end
    [1,1,results[0][1],results[1][1],results[0][2],2,2]
  ensure
    $game_map.events[1]=original
    $player.party.replace(original_party) if original_party
    $PokemonGlobal.blue_story_mode=old_mode
    @qa_actor=nil
    @accept=false
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HALA_BATTLE6000_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HALA_BATTLE6000_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable Windows profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($data_system.start_map_id==278 && $game_map.map_id==278 &&
         !GameData::Species.try_get(:BULBASAUR).nil?,"compiled Kanto baseline missing")
    $map_factory.setup(276)
    need(position[0]==276 && [$game_map.width,$game_map.height]==[50,20],"Pallet tileset owner missing")
    palette=load_data("Data/Map276.rxdata").tileset_id
    phase=ENV.fetch("BLUE_ALOLA_HALA_BATTLE6000_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6000.rxdata") && Dir.empty?(saves),"Iki mounted during baseline")
      File.binwrite("Data/blue-alola-hala-battle6000-baseline.txt",[nonce,BASELINE,276,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6000.rxdata") &&
         [6001,6010,6028,6029,6030,6031].none? { |i| File.exist?("Data/Map#{i}.rxdata") },
         "unexpected neighbor/interior substitution or missing route phase")
    native=load_data("Data/Map6000.rxdata")
    need(native.tileset_id==palette && native.events.keys==[1],"wrong authored map or palette")
    e=native.events[1]
    need(e.x==15 && e.y==15 && e.pages.length==1,"fixture actor or geometry moved")
    page=e.pages[0]
    need(page.trigger==0 && page.graphic.character_name=="NPC_FRLG_Gentleman" &&
         page.graphic.direction==4 && page.list.length==1 && page.list[0].code==0,
         "fixture fallback identity or action altered")
    $map_factory.setup(ID)
    $game_player.moveto(14,25) # first disposable placement only
    need(position==[ID,14,25] && [$game_map.width,$game_map.height]==[29,27] &&
         $game_map.events.keys==[1],"engine did not load exactly one fixture actor")
    actor=$game_map.events[1]
    need(actor.x==15 && actor.y==15 && actor.direction==4 &&
         actor.character_name=="NPC_FRLG_Gentleman" && !actor.through &&
         File.file?("Graphics/Characters/NPC_FRLG_Gentleman.png"),"stock walking actor not bound natively")
    @factory=$map_factory
    @walk=@blocked=0
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
      Battle::Battler.prepend(ObservedMove)
      EventHandlers.add(:on_end_battle,END_KEY,proc { |decision,can_lose| @witness.callback(decision,can_lose) if @witness })
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) do
        step(2,position,false) # sealed southern terrain edge
        go_to(14,15)
        step(6,position,false) # actor remains an actual obstacle (not through)
        need($game_player.direction==6 && !pbMapInterpreter.running? &&
             actor.direction==4,"contact did not reach a face-to-face inert state")
        @roster_count=compile_disposable_trainer(profile,saves,actor)
        @duel=exercise_battles($scene,actor,saves)
        go_to(14,13)
        go_to(14,15)
        go_to(14,25)
      end
      need(@walk==24 && @blocked==2 && @roster_count==3 && position==[ID,14,25] &&
           $game_map.events.keys==[1] && actor.equal?($game_map.events[1]) &&
           !pbMapInterpreter.running? && !$game_temp.player_transferring && Dir.empty?(saves),
           "native totals, caps, stock actor or save isolation changed")
      File.binwrite("Data/blue-alola-hala-battle6000-pass.txt",[nonce,MARKER,ID,@walk,@blocked,1,@roster_count,1,0,*@duel].join(","))
      puts MARKER
    ensure
      EventHandlers.remove(:on_end_battle,END_KEY)
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
