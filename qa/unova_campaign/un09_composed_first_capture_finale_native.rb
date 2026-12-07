module BlueUnovaCastleAnchorQA
  STAMP="N_CASTLE_ANCHOR_N_SCENE_SEEN".freeze
  LINE="N: Chegamos ao lugar onde o futuro de Unova será decidido."
  def self.scene
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4040 || !$game_player ||
      [$game_player.x,$game_player.y]!=[54,10] || $game_player.direction!=8
    s=BlueUnovaFennelCut.regional_state
    return false unless s && BlueRegions.local_achievements(s,"UNOVA").include?("LEGEND")
    f=s.fetch("field_events")
    known=f.fetch("UNOVA",[])
    return false unless known.include?(BlueUnovaCastleEmptyGate::ELITE) && !known.include?(STAMP)
    @busy=true
    begin
      pbMessage(LINE)
      f["UNOVA"]=known+[STAMP]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaCastleEmptyGate
  QA=BlueMapIDComposedQA
  ELITE="UNOVA_FIRST_ELITE_FOUR_WINS_RECORDED".freeze
  LINKS=[
    [4022,1,[30,35],4040,[8,53]],[4040,2,[22,42],4040,[31,39]],
    [4040,4,[40,27],4040,[47,20]],[4040,5,[46,21],4040,[39,27]],
    [4040,3,[30,40],4040,[21,42]],[4040,1,[8,54],4022,[30,36]]
  ].map { |m,id,p,to,at| {"source"=>m,"event"=>id,"threshold"=>p,"destination"=>to,"arrival"=>at} }.freeze
  def self.open?
    return false if $DEBUG || QA.position!=[4022,30,35]
    state=BlueUnovaFennelCut.regional_state
    state && state.fetch("field_events").fetch("UNOVA",[]).include?(ELITE) &&
      BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
  end
  def self.closed
    QA.start_door(LINKS.first)
    i=QA.start_interpreter(1)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"unqualified Castle access")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4022,30,35],"closed gate transferred")
    QA.step(2)
  end
end

# First-dragon native QA event only. Load after Castle geometry/access/anchor proof.
# It never enables second-dragon encounter, credits, installed routes or campaign gates.
module BlueUnovaFirstDragonCaptureQA
  SPECIES=[:RESHIRAM,:ZEKROM].freeze
  ANCHOR=[4040,54,10].freeze
  KEY="unova_first_dragon_qa".freeze
  SCENE="N_CASTLE_ANCHOR_N_SCENE_SEEN".freeze
  ELITE="UNOVA_FIRST_ELITE_FOUR_WINS_RECORDED".freeze
  def self.context
    return nil if @busy || $DEBUG || !$game_map || !$game_player ||
      [$game_map.map_id,$game_player.x,$game_player.y]!=ANCHOR || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
    flags=state.fetch("field_events").fetch("UNOVA",[])
    state if flags.include?(SCENE) && flags.include?(ELITE)
  end
  def self.adventure
    ENV.fetch("BLUE_MAPID_NONCE").dup.freeze
  end
  def self.record(state)
    rec=state[KEY]
    return nil unless rec.is_a?(Hash) && rec["adventure"]==adventure && rec["anchor"]==ANCHOR &&
      SPECIES.map(&:to_s).include?(rec["first"])
    rec
  end
  def self.owned
    entries=$player.party.dup
    $PokemonStorage.maxBoxes.times do |b|
      $PokemonStorage.maxPokemon(b).times do |i|
        mon=$PokemonStorage[b,i]
        entries<<mon if mon
      end
    end
    entries
  end
  def self.ready?(state)
    return false unless state && $player && $player.able_pokemon_count>0 && $PokemonStorage
    return false if $player.party_full? && $PokemonStorage.full?
    record=record(state)
    return false if state.key?(KEY) && !record
    !record || record["receipt"].nil?
  end
  def self.interact
    state=context
    return false unless ready?(state)
    rec=record(state)
    if !rec
      index=pbMessage("Qual dragão você quer encontrar?",
        ["Reshiram","Zekrom","Ainda não"],-1)
      return false unless index==0 || index==1
      rec={"adventure"=>adventure,"anchor"=>ANCHOR.dup,"first"=>SPECIES.fetch(index).to_s,"receipt"=>nil}
      state[KEY]=rec
    end
    species=rec.fetch("first").to_sym
    return false unless GameData::Species.exists?(species)
    foe=Pokemon.new(species,50)
    before=owned
    pid=foe.personalID
    return false if before.any? { |mon| mon.personalID==pid }
    @busy=true
    begin
      setBattleRule("single","canlose","outcomeVar",0)
      outcome=WildBattle.start_core(foe)
      return false unless outcome==4 && $PokemonGlobal.blue_regions.equal?(state) &&
        record(state).equal?(rec) && [$game_map.map_id,$game_player.x,$game_player.y]==ANCHOR
      matching=owned.select { |mon| mon.personalID==pid && mon.species==species }
      return false unless matching.length==1 && matching.first.equal?(foe) && !before.include?(matching.first)
      rec["receipt"]={"adventure"=>adventure,"anchor"=>ANCHOR.dup,"species"=>species.to_s,
        "personal_id"=>pid,"storage"=>($player.party.include?(foe) ? "party" : "box")}
      true
    ensure
      @busy=false
    end
  end
end

# QA finale stage; never use it in profiles other than the isolated native suite.
module BlueUnovaFinaleBattlesQA
  REMEMBER_N="N_CASTLE_FIRST_N_DEFEATED".freeze
  REMEMBER_G="N_CASTLE_FIRST_GHETSIS_DEFEATED".freeze
  FINISHED="N_CASTLE_FIRST_CREDITS_CUE".freeze
  N_TYPE=:UNOVA_QA_KANTO_CASTLE_N
  G_TYPE=:UNOVA_QA_KANTO_CASTLE_GHETSIS
  FIRST=BlueUnovaFirstDragonCaptureQA
  ACTUAL=BlueUnovaCastleFinaleBW1
  def self.at?(x,y)
    !$DEBUG && $game_map && $game_map.map_id==4040 && $game_player &&
      [$game_player.x,$game_player.y]==[x,y] && $game_player.direction==8
  end
  def self.state_with_real_receipt
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
    rec=FIRST.record(state)
    return nil unless rec && rec["receipt"].is_a?(Hash)
    proof=rec.fetch("receipt")
    return nil unless proof["anchor"]==FIRST::ANCHOR && proof["adventure"]==rec["adventure"] &&
      proof["species"]==rec["first"] && proof["personal_id"].is_a?(Integer)
    mon=FIRST.owned.select { |p| p.personalID==proof["personal_id"] && p.species.to_s==proof["species"] }
    return nil unless mon.size==1
    [state,rec]
  end
  def self.team(name,rows,type)
    t=NPCTrainer.new(name,type)
    t.party.replace(rows.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender unless gender==2
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |id| Pokemon::Move.new(id) })
      mon
    end)
    t
  end
  def self.rows(t)
    t.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  def self.fight(opponent)
    return false if @busy || !$player || $player.able_pokemon_count<1
    bundle=state_with_real_receipt
    return false unless bundle
    state,rec=bundle
    store=state.fetch("field_events")
    flags=store.fetch("UNOVA",[])
    if opponent==:n
      return false unless at?(54,10) && !flags.include?(REMEMBER_N)
      team=team("N",ACTUAL.n_party(rec.fetch("first").to_sym),N_TYPE)
      mark=REMEMBER_N
    else
      return false unless at?(58,12) && flags.include?(REMEMBER_N) && !flags.include?(REMEMBER_G)
      team=team("Ghetsis",ACTUAL::GHETSIS,G_TYPE)
      mark=REMEMBER_G
    end
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(team)==1
      store["UNOVA"]=flags+[mark]
      true
    ensure
      @busy=false
    end
  end
  def self.final_words
    return false if @busy || !at?(56,8)
    bundle=state_with_real_receipt
    return false unless bundle
    state,_=bundle
    e=state.fetch("field_events")
    flags=e.fetch("UNOVA",[])
    return false unless flags.include?(REMEMBER_N) && flags.include?(REMEMBER_G) && !flags.include?(FINISHED)
    @busy=true
    begin
      pbMessage("N: Mesmo escolhendo caminhos diferentes, ainda podemos escutar um ao outro.")
      pbMessage("Alder: Cheren, venha comigo. Nós vamos levar Ghetsis.")
      e["UNOVA"]=flags+[FINISHED]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaFirstDragonEventQA
  def self.talk
    state=BlueUnovaFennelCut.regional_state
    marks=state && state.fetch("field_events").fetch("UNOVA",[])
    return false unless marks
    return BlueUnovaCastleAnchorQA.scene unless marks.include?(BlueUnovaCastleAnchorQA::STAMP)
    return BlueUnovaFinaleBattlesQA.fight(:n) if BlueUnovaFinaleBattlesQA.state_with_real_receipt
    BlueUnovaFirstDragonCaptureQA.interact
  end
end

module BlueUnovaFirstDragonReceiptQA
  E=BlueUnovaCastleEmptyGate
  A=BlueUnovaFirstDragonCaptureQA
  QA=BlueMapIDComposedQA
  def self.face
    QA.path_to([54,10]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(6).starting,"the proven anchor actor did not activate")
    it=QA.start_interpreter(6)
    limit=System.uptime+170
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"the Castle event unexpectedly moved or stalled")
      Graphics.update if it.running?
    end
  end

  F=BlueUnovaFinaleBattlesQA
  def self.face_other(point,event_id)
    QA.path_to(point).each { |step| QA.step(step) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(event_id).starting,"finale actor unavailable at #{point.inspect}")
    it=QA.start_interpreter(event_id)
    max=System.uptime+160
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"finale actor stalled or changed map")
      Graphics.update if it.running?
    end
  end
  def self.set_party_for_finale(good,opponent=:n)
    hero=Pokemon.new(good ? :MEWTWO : :MAGIKARP,good ? 100 : 2)
    lead=opponent==:ghetsis ? :ENERGYBALL : :ICEBEAM
    hero.moves.replace((good ? [lead,:AURASPHERE,:SHADOWBALL,:DAZZLINGGLEAM] : [:SPLASH]).map { |m| Pokemon::Move.new(m) })
    if good
      # Fully train only the disposable player fixture. Enemy BW1 stats and rules stay stock.
      GameData::Stat.each_main { |stat| hero.iv[stat.id]=31 }
      %i[SPECIAL_ATTACK SPEED].each { |stat| hero.ev[stat]=252 }
      hero.ev[:HP]=4
      hero.calc_stats
      hero.heal
      hero.item=:EXPERTBELT
      if opponent==:ghetsis && $bag.quantity(:FULLRESTORE)==0
        QA.require!($bag.add_all(:FULLRESTORE,1),"scratch Ghetsis rematch cannot stock a Full Restore")
      end
    else
      hero.hp=1
    end
    $player.party.replace([hero])
  end
  def self.hold_in_box(adopted)
    return nil unless $player.party.include?(adopted)
    index=$PokemonStorage.pbStoreCaught(adopted)
    QA.require!(index && index>=0,"could not hold the exact captured Dragon in a disposable Box")
    at=(0...$PokemonStorage.maxPokemon(index)).find { |slot| $PokemonStorage[index,slot].equal?(adopted) }
    QA.require!(!at.nil? && $player.party.delete(adopted).equal?(adopted),"deposit did not preserve the exact creature")
    [index,at]
  end
  def self.restore_to_party(adopted,witness)
    return unless witness
    box,slot=witness
    QA.require!($PokemonStorage[box,slot].equal?(adopted),"temporary native storage lost the captured creature")
    $PokemonStorage[box,slot]=nil
    $player.party<<adopted
    QA.require!(A.owned.count { |mon| mon.personalID==adopted.personalID }==1,"withdrawal created a duplicate capture")
  end
  def self.battle_hooks
    chosen=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        if $blue_dragon_action==:trainer
          File.binwrite($blue_finale_stage,"stock #{$blue_finale_active_trainer.inspect} command menu turn #{@rounds}")
        end
        raise "native Dragon encounter exceeded turn guard" if @rounds>24
        return 3 if $blue_dragon_action==:flee
        return 1 if $blue_dragon_action==:catch
        hero=@battle.battlers[0]
        if $blue_finale_active_trainer&.first=="Ghetsis" && hero&.species==:MEWTWO &&
            (hero.hp<=190 || (hero.hp<hero.totalhp && hero.status!=:NONE)) && (@heals || 0)<4
          @heals=(@heals || 0)+1
          return 1
        end
        0
      end
      # Persist exact native actions before a failed assertion can hide the battle trace.
      def remember_turn(move)
        return unless $blue_dragon_action==:trainer
        left,right=@battle.battlers.values_at(0,1)
        File.open($blue_finale_stage+".battle","ab") do |log|
          log.puts [@rounds,left&.species,left&.hp,right&.species,right&.hp,left&.moves&.[](move)&.id,right&.pokemon&.form,right&.pbTypes,left&.lastMoveUsed].inspect
        end
      end
      def pbFightMenu(*)
        chosen=0
        # The single-move loss control must select Splash, not the rematch palette.
        if $blue_dragon_action==:trainer && @battle.battlers[0]&.species==:MEWTWO
          foe=@battle.battlers[1]&.species
          chosen=1 if %i[KLINKLANG VANILLUXE BISHARP CARRACOSTA].include?(foe)
          chosen=2 if %i[COFAGRIGUS CHANDELURE].include?(foe)
          chosen=3 if %i[ZOROARK HYDREIGON].include?(foe)
          chosen=1 if foe==:BOUFFALANT
          # Ghetsis lead slot is Energy Ball: stock Decades Eelektross is Water/Electric.
          chosen=0 if %i[SEISMITOAD EELEKTROSS].include?(foe)
        end
        remember_turn(chosen)
        raise "could not use the stock move" unless yield(chosen)
      end
      def pbItemMenu(*)
        adapter=Object.new
        def adapter.pbDisplay(*); end
        def adapter.pbConfirm(*); false; end
        if $blue_dragon_action==:trainer
          File.open($blue_finale_stage+".battle","ab") { |log| log.puts "Ghetsis rematch: stock Full Restore on party slot 0" }
          raise "stock battle refused scratch Full Restore" unless yield(:FULLRESTORE,1,0,-1,adapter)
        else
          raise "stock battle did not allow a Master Ball" unless yield(:MASTERBALL,4,1,-1,adapter)
        end
        true
      end
      def pbChooseTarget(*); 1; end
      def pbShowCommands(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){chosen.new} })
    WildBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        chosen=args.first
        raise "wild encounter was not the actual selected object" unless chosen.is_a?(Pokemon)
        result=super
        $blue_wild_receipts<<[chosen.species,chosen.personalID,result]
        result
      end
    end)
  end

  def self.prove(profile)
    slot=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(slot),"scratch save directory reused")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4022,4040].all? { |id| infos.key?(id) } &&
      ![4045,4055,4074].any? { |id| infos.key?(id) },"wrong native capture scope")
    selected=ENV.fetch("BLUE_UNOVA_FIRST_DRAGON").to_sym
    QA.require!(A::SPECIES.include?(selected)&&GameData::Species.exists?(selected),"missing true stock species")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4022,30,52]
    Game.start_new
    $game_system.encounter_disabled=true
    $PokemonStorage=PokemonStorage.new
    $PokemonSystem.sendtoboxes=1 if $PokemonSystem.respond_to?(:sendtoboxes=)
    $PokemonSystem.givenicknames=1 if $PokemonSystem.respond_to?(:givenicknames=)
    $player.has_pokedex=false if $player.respond_to?(:has_pokedex=)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","LEGEND"),"missing Legend antecedent")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[E::ELITE]
    progress=File.join(profile,"stage.txt")
    battles=[]
    $blue_wild_receipts=battles
    $blue_dragon_option=2
    $blue_menu_seen=[]
    $blue_castle_neutral=[]
    def BlueUnovaCastleAnchorQA.pbMessage(line); $blue_castle_neutral<<line; end
    def BlueUnovaFirstDragonCaptureQA.pbMessage(_,commands,_cancel)
      $blue_menu_seen<<commands
      $blue_dragon_option
    end
    battle_hooks
    [F::N_TYPE,F::G_TYPE].each { |id| GameData::TrainerType.register({id:id,real_name:"Plasma finale QA",gender:0,base_money:0,skill_level:32}) }
    %i[RESHIRAM ZEKROM].each do |first|
      expected=BlueUnovaCastleFinaleBW1.n_party(first)
      QA.require!(F.rows(F.team("N",expected,F::N_TYPE))==expected,"N's engine party variant changed")
    end
    QA.require!(F.rows(F.team("Ghetsis",BlueUnovaCastleFinaleBW1::GHETSIS,F::G_TYPE))==BlueUnovaCastleFinaleBW1::GHETSIS,
      "Ghetsis's stock roster differs")
    $blue_finale_battles=[]
    $blue_finale_stage=progress
    trace_updates=Module.new do
      def update(*args)
        if $blue_finale_active_trainer
          now=System.uptime
          if !$blue_finale_trace_tick || now-$blue_finale_trace_tick>7
            $blue_finale_trace_tick=now
            File.open($blue_finale_stage+".graphics","ab") do |log|
              log.puts "#{$blue_finale_active_trainer}: "+caller_locations(1,24).map { |loc| "#{loc.path}:#{loc.lineno}:#{loc.label}" }.join(" > ")
            end
          end
        end
        super
      end
    end
    Graphics.singleton_class.prepend(trace_updates)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        t=args.fetch(0)
        chosen=ENV.fetch("BLUE_UNOVA_FIRST_DRAGON").to_sym
        expected=t.name=="N" ? BlueUnovaCastleFinaleBW1.n_party(chosen) : BlueUnovaCastleFinaleBW1::GHETSIS
        raise "wrong first finale roster" unless ["N","Ghetsis"].include?(t.name) && BlueUnovaFinaleBattlesQA.rows(t)==expected
        File.binwrite($blue_finale_stage,"entered stock #{t.name} battle with #{t.party.first.species}")
        $blue_finale_active_trainer=[t.name,t.party.first.species,$player.party.first.species]
        $blue_finale_trace_tick=nil
        begin
          decision=super
        ensure
          $blue_finale_active_trainer=nil
        end
        File.binwrite($blue_finale_stage,"stock #{t.name} returned #{decision.inspect}")
        $blue_finale_battles<<[t.name,decision,t.party.first.species]
        decision
      end
    end)
    walk=E::LINKS.first(3).map { |edge| QA.cross(scene,edge) }
    hero=Pokemon.new(:MEWTWO,100)
    hero.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([hero])
    face
    QA.require!(flags["UNOVA"]==[E::ELITE,BlueUnovaCastleAnchorQA::STAMP] &&
      $blue_castle_neutral.size==1 && battles.empty?,"scene did not precede the choice")
    face
    QA.require!(!state.key?(A::KEY) && battles.empty? &&
      $blue_menu_seen.last==["Reshiram","Zekrom","Ainda não"],"menu cancellation fixed a species")
    File.binwrite(progress,"stock fleeing check")
    $blue_dragon_option=A::SPECIES.index(selected)
    $blue_dragon_action=:flee
    face
    rec=A.record(state)
    QA.require!(rec && rec["first"]==selected.to_s && rec["receipt"].nil? && battles.map(&:last)==[3],
      "flee was not a native non-capture or lost the selection")
    $blue_dragon_option=(1-$blue_dragon_option)
    $blue_dragon_action=:ko
    face
    QA.require!(A.record(state).equal?(rec) && rec["first"]==selected.to_s && rec["receipt"].nil? &&
      battles.map(&:last)==[3,1] && battles.all? { |e| e.first==selected },"KO advanced or changed the chosen dragon")
    old_storage=$PokemonStorage
    $PokemonStorage=PokemonStorage.new(1,1)
    $PokemonStorage[0,0]=Pokemon.new(:PIDGEY,5)
    full_party=[hero,*Array.new(5) { Pokemon.new(:PIDGEY,5) }]
    $player.party.replace(full_party)
    QA.require!($PokemonStorage.full? && $player.party_full?,"full native storage control is invalid")
    face
    QA.require!(rec["receipt"].nil? && battles.size==2,"full Box started or counted another encounter")
    $PokemonStorage=old_storage
    $player.party.replace(selected==:ZEKROM ? full_party : [hero])
    before_ball=$bag.quantity(:MASTERBALL)
    consumed=GameData::Item.get(:MASTERBALL).consumed_after_use?
    QA.require!($bag.add_all(:MASTERBALL,1),"scratch Master Ball unavailable")
    File.binwrite(progress,"stock capture and store")
    $blue_dragon_action=:catch
    face
    item=rec.fetch("receipt")
    expected_slot=selected==:ZEKROM ? "box" : "party"
    QA.require!(item && item["storage"]==expected_slot && item["personal_id"]==battles.last[1] &&
      item["species"]==selected.to_s && battles.map(&:last)==[3,1,4] &&
      $bag.quantity(:MASTERBALL)==before_ball+(consumed ? 0 : 1) &&
      A.owned.count { |mon| mon.personalID==item["personal_id"] }==1,
      "stock result did not create exactly one captured instance in the correct storage")
    captured=A.owned.find { |mon| mon.personalID==item["personal_id"] }
    # Keep the genuine captured object in stock storage while testing a one-battler loss.
    # A fainted reserve in the test party must not provoke an unattended switch prompt.
    holding=hold_in_box(captured)
    rival_dragon=(A::SPECIES-[selected]).fetch(0)
    $blue_finale_lines=[]
    def BlueUnovaFinaleBattlesQA.pbMessage(line); $blue_finale_lines<<line; end
    $blue_dragon_action=:trainer
    File.binwrite(progress,"Ghetsis early negative before N")
    face_other([58,12],7)
    File.binwrite(progress,"farewell early negative before N")
    face_other([56,8],8)
    QA.require!($blue_finale_battles.empty? && $blue_finale_lines.empty?,"finale skipped N's battle")
    File.binwrite(progress,"prepare N defeat control")
    set_party_for_finale(false)
    File.binwrite(progress,"face N for defeat control")
    face
    QA.require!($blue_finale_battles==[["N",2,rival_dragon]] && !flags["UNOVA"].include?(F::REMEMBER_N),
      "defeat against N advanced the finale")
    File.binwrite(progress,"face N for rematch")
    set_party_for_finale(true)
    face
    QA.require!($blue_finale_battles.last==["N",1,rival_dragon] && flags["UNOVA"].include?(F::REMEMBER_N),
      "N rematch native receipts #{$blue_finale_battles.inspect}; missing victory or checkpoint")
    File.binwrite(progress,"repeat N after rematch")
    face
    QA.require!($blue_finale_battles==[["N",2,rival_dragon],["N",1,rival_dragon]] && flags["UNOVA"].include?(F::REMEMBER_N),
      "N native receipts #{$blue_finale_battles.inspect}; expected opposite #{rival_dragon}, stamp=#{flags["UNOVA"].include?(F::REMEMBER_N)}")
    File.binwrite(progress,"native Ghetsis battle and closing cue")
    set_party_for_finale(false,:ghetsis)
    face_other([58,12],7)
    QA.require!($blue_finale_battles.last==["Ghetsis",2,:COFAGRIGUS] && !flags["UNOVA"].include?(F::REMEMBER_G),
      "defeat against Ghetsis advanced the finale")
    set_party_for_finale(true,:ghetsis)
    face_other([58,12],7)
    QA.require!($blue_finale_battles.last==["Ghetsis",1,:COFAGRIGUS] && flags["UNOVA"].include?(F::REMEMBER_G),
      "Ghetsis rematch native receipts #{$blue_finale_battles.inspect}; missing victory or checkpoint")
    face_other([58,12],7)
    face_other([56,8],8)
    face_other([56,8],8)
    QA.require!($blue_finale_battles==[["N",2,rival_dragon],["N",1,rival_dragon],["Ghetsis",2,:COFAGRIGUS],["Ghetsis",1,:COFAGRIGUS]] &&
      flags["UNOVA"].last(3)==[F::REMEMBER_N,F::REMEMBER_G,F::FINISHED] && $blue_finale_lines.size==2,
      "finale native receipts #{$blue_finale_battles.inspect}; stamps=#{flags["UNOVA"].last(3).inspect}; lines=#{$blue_finale_lines.size}")
    restore_to_party(captured,holding)
    E::LINKS.last(3).each { |edge| walk<<QA.cross(scene,edge) }
    QA.require!(walk.size==6 && walk.all? { |edge| edge.fetch("steps")>0 } &&
      QA.position==[4022,30,36] && battles.size==3 && A.record(state).fetch("receipt")==item &&
      !flags["UNOVA"].any? { |stamp| stamp.include?("SECOND_DRAGON") } &&
      (Dir.children(slot)-["Auto 1.rxdata"]).empty?,
      "capture duplicated, unlocked the second, or ended outside controlled profile")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+
      "\n#{selected}|#{expected_slot}|3:1:4|N2:1:G2:1|2|"+Dir.children(slot).length.to_s)
  ensure
    scene.dispose if scene
  end
end


begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCastleEmptyGateQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCastleEmptyGateQANoModal)
  PluginManager.runPlugins
  BlueUnovaFirstDragonReceiptQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
