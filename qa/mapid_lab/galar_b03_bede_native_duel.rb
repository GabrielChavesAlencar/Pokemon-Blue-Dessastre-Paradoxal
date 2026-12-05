# QA only; field event stays inert on disk and in memory.
module BlueBedeDuelProof
  FIELD=BlueGalarBedeFieldProbe
  DATA=BlueBedeRuntimeData
  END_KEY=:blue_bede_duel_disposable_end

  def self.need(ok,why); FIELD.need(ok,why); end
  def self.witness; @witness; end
  def self.move; @move; end
  def self.shape(party)
    party.map { |p| [p.species.to_s,p.level,p.gender,p.moves.map { |m| m.id.to_s }] }
  end

  def self.owned!(actor)
    need(actor.equal?($game_map.events[1]) && FIELD.pos==[7026,37,7] &&
         actor.name=="Bede" && [actor.x,actor.y]==[37,6] && actor.direction==2 &&
         actor.character_name=="trainer_PSYCHIC_M" && !actor.through &&
         !actor.starting && actor.list.map { |command| command.code }==[0] &&
         $game_player.direction==8 && FIELD.idle?,"Galar disposable contact no longer matches exact owned Bede")
  end

  def self.on_native_start(battle)
    party=battle.pbParty(1).compact
    need(@witness && Array(battle.opponent).length==1 && Array(battle.opponent).first.equal?(@foe) &&
         shape(party)==@roster && party.all? { |p| p.item.nil? } && battle.decision==0 &&
         !BlueStory.story? && !BlueCampaign.active?,"wrong actual native opponent, restored roster or mode")
    @witness.started(battle,true)
  end

  module DriveScene
    def pbStartBattle(battle)
      super
      BlueBedeDuelProof.on_native_start(battle)
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbFightMenu(index,*)
      wanted=BlueBedeDuelProof.move
      slot=@battle.battlers[index].moves.index { |m| m && m.id==wanted }
      BlueBedeDuelProof.need(slot && (yield slot),"native fight menu refused the scoped move")
      BlueBedeDuelProof.witness.command(@battle)
    end
    def pbEndBattle(result)
      BlueBedeDuelProof.witness.graphics(@battle,result,@battle.decision)
      super
    end
  end

  module SelectScene
    def create_battle_scene
      s=super
      if BlueBedeDuelProof.witness
        BlueBedeDuelProof.need(s.is_a?(Battle::Scene),"no native graphical battle scene")
        s.extend(DriveScene)
      end
      s
    end
  end

  def self.no_progress
    [Marshal.dump([$game_variables,$game_switches,$game_self_switches]),Marshal.dump($bag),
     $player.money,$player.badges.dup,Marshal.dump($PokemonGlobal.blue_story_wins),$game_system.save_count]
  end

  def self.contact(actor,accept,goal)
    owned!(actor)
    return false if !accept || @completed
    need(!BattleCreationHelperMethods.skip_battle? && !$DEBUG &&
         !$game_temp.waiting_trainer && $game_temp.battle_rules.empty?,"scoped battle cannot start normally")
    @foe=GameData::Trainer.get(DATA::TYPE,"Bede",0).to_trainer
    need(shape(@foe.party)==@roster && @foe.items.empty?,"actual duel foe differs")
    @witness=BlueBedeDuelWitness::Outcome.new(goal)
    setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
    need($game_temp.battle_rules["outcomeVar"]==-1 && $game_temp.battle_rules["canLose"].equal?(true),
         "native rules cannot fence blackout or ordinary battle outcome")
    @completed=@witness.returned(TrainerBattle.start_core(@foe))
    @commands=@witness.commands
    true
  ensure
    if @witness
      $game_temp.clear_battle_rules
      @witness=nil
      @foe=nil
    end
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_GALAR_BEDE_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    nonce=ENV.fetch("BLUE_GALAR_BEDE_NONCE")
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && SaveData::SAVE_DIR==saves && Dir.empty?(saves),
         "duel not protected by original no-save fence")
    data=DATA.read_expectations(File.binread(File.join(profile,"moves-and-party.tsv")))
    @roster=data.fetch("party")
    need(File.binread(File.join(profile,"runtime-data-result.tsv"))==DATA.result(nonce,@roster,[80,80]),
         "same-process restored data/portrait proof not available")
    actor=$game_map.events.fetch(1)
    $game_player.moveto(37,7)
    $game_player.turn_generic(8)
    owned!(actor)
    initial=$player.party.dup
    story_mode=$PokemonGlobal.blue_story_mode
    factory=$map_factory
    old_scene=$scene
    t=GameData::TrainerType::DATA
    f=GameData::Trainer::DATA
    need(!t.key?(DATA::TYPE) && !f.key?(DATA::KEY),"temporary Bede trainer was not cleared")
    scene=Scene_Map.new
    registered=false
    begin
      $scene=scene
      scene.send(:createSpritesets)
      Graphics.transition(0)
      $PokemonGlobal.blue_story_mode=:battle
      need(!BlueStory.story? && !BlueCampaign.active?,"disposable battle mode unavailable")
      need(defined?(DexNavMapData) && Settings::DEXNAX_GLOBAL_STORAGE_VARIABLE_ID==44 &&
           respond_to?(:safeAccessDexNav,true),"stock DexNav bridge unavailable")
      dex=safeAccessDexNav
      need(dex.instance_of?(DexNavMapData) && !dex.is_active? && !dex.in_battle && dex.active_chain==0 &&
           $game_variables[44].equal?(dex),"neutral DexNav not established")
      GameData::TrainerType.register(id:DATA::TYPE,real_name:"Pokémon Trainer",gender:0,base_money:0)
      registered=true
      roster=@roster.map { |id,lvl,sex,ms| {species:id.to_sym,level:lvl,gender:sex,moves:ms.map(&:to_sym)} }
      GameData::Trainer.register(id:DATA::KEY,trainer_type:DATA::TYPE,real_name:"Bede",version:0,pokemon:roster,items:[])
      need(GameData::TrainerType.front_sprite_filename(DATA::TYPE)=="Graphics/Trainers/#{DATA::TYPE}",
           "credited opponent front not visible to battle engine")
      BattleCreationHelperMethods.singleton_class.prepend(SelectScene)
      EventHandlers.add(:on_end_battle,END_KEY,proc { |decision,canlose| @witness.callback(decision,canlose) if @witness })
      progress=no_progress
      outcomes=[1,2].map do |goal|
        @completed=nil
        @commands=0
        @move=goal==1 ? :DARKPULSE : :SPLASH
        ally=Pokemon.new(goal==1 ? :UMBREON : :MAGIKARP,goal==1 ? 100 : 1)
        ally.moves=[Pokemon::Move.new(@move)]
        $player.party.replace([ally])
        hp=ally.hp
        need(!contact(actor,false,goal) && @commands==0 && ally.hp==hp && no_progress==progress,
             "declining contacted Bede caused a battle or grant")
        need(contact(actor,true,goal) && @completed==goal && @commands.between?(1,24),
             "native Bede outcome did not complete")
        owned!(actor)
        need($map_factory.equal?(factory) && $player.party==[ally] && no_progress==progress &&
             Dir.empty?(saves),"duel changed campaign, party ownership or saves")
        proof=[@completed,@commands]
        need(!contact(actor,true,goal) && proof==[@completed,@commands] && no_progress==progress,
             "repeat contact duplicated a disposable battle")
        proof
      end
      need(outcomes.map(&:first)==[1,2] && no_progress==progress && Dir.empty?(saves),"native endpoint differs")
      File.binwrite(File.join(profile,"duel-proof.tsv"),[nonce,1,outcomes[0][1],2,outcomes[1][1],2,2,0,0].join("\t")+"\n")
    ensure
      EventHandlers.remove(:on_end_battle,END_KEY)
      f.delete(DATA::KEY) if registered
      t.delete(DATA::TYPE) if registered
      @witness=nil
      @foe=nil
      $PokemonGlobal.blue_story_mode=story_mode
      $player.party.replace(initial)
      scene.send(:disposeSpritesets) if scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
    need(!t.key?(DATA::TYPE) && !f.key?(DATA::KEY) && $player.party==initial &&
         $game_map.events[1].equal?(actor) && Dir.empty?(saves),"duel fixture did not fully restore")
  end
end
