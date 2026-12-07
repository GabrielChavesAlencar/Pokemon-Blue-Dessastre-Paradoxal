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
module BlueUnovaCreditsDisplayQA
  STAMP="N_CASTLE_NATIVE_CREDITS_ENDED".freeze
  def self.play_once(state)
    f=state.fetch("field_events")
    marks=f.fetch("UNOVA",[])
    return false unless marks.include?(BlueUnovaFinaleBattlesQA::FINISHED) && !marks.include?(STAMP)
    return false if $PokemonGlobal.creditsPlayed
    original=$scene
    klass=Class.new(Scene_Credits) do
      def get_text
        rows=super
        $blue_credits_lines=rows.size
        rows
      end
      def update(*args)
        super
        $blue_credits_updates=($blue_credits_updates || 0)+1
        return unless $blue_credits_updates==1
        raise "stock credits timer was not recognized" unless @timer_start.is_a?(Numeric) && @total_height.is_a?(Numeric)
        # The engine's own completion condition still sees its real scroll ending.
        @timer_start-=(@total_height+4*Graphics.height+300).to_f/Scene_Credits::SCROLL_SPEED
      end
    end
    $blue_credits_updates=0
    $blue_credits_lines=0
    backgrounds=Scene_Credits.const_get(:BACKGROUNDS_LIST)
    Scene_Credits.send(:remove_const,:BACKGROUNDS_LIST)
    Scene_Credits.const_set(:BACKGROUNDS_LIST,["BlueUnovaKantoCreditsQA"].freeze)
    begin
      view=klass.new
      $scene=view
      view.main
      raise "stock credits did not render and leave through native Scene_Map" unless
        $PokemonGlobal.creditsPlayed && $scene.is_a?(Scene_Map) && !$scene.equal?(original) &&
        $blue_credits_lines>0 && $blue_credits_updates>=2
    ensure
      $scene=original
      Scene_Credits.send(:remove_const,:BACKGROUNDS_LIST)
      Scene_Credits.const_set(:BACKGROUNDS_LIST,backgrounds)
    end
    f["UNOVA"]=marks+[STAMP]
    true
  end
end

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
      BlueUnovaCreditsDisplayQA.play_once(state)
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
        actor=$blue_finale_active_trainer&.first
        post=BlueUnovaPostgameTrialQA::POS.key?(actor)
        if (actor=="Ghetsis" || post) && hero && hero.species!=:MAGIKARP &&
            (hero.hp<=(post ? 220 : 190) || (hero.hp<hero.totalhp && hero.status!=:NONE)) && (@heals || 0)<(post ? 7 : 4)
          @heals=(@heals || 0)+1
          File.open($blue_finale_stage+".battle","ab") { |log| log.puts [actor,:RESTORE_REQUEST,hero.species,hero.hp,hero.status,@heals].inspect }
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
        left,right=@battle.battlers.values_at(0,1)
        if BlueUnovaPostgameTrialQA::POS.key?($blue_finale_active_trainer&.first) && left.species!=:MAGIKARP
          # Reuse the engine's selection policy: PP, Disable, Encore and other locks.
          legal=left.moves.each_with_index.select { |_move,index| @battle.pbCanChooseMove?(left.index,index,false) }
          raise "native fight menu appeared without a legal postgame move" if legal.empty?
          legal.sort_by! do |move,index|
            meta=GameData::Move.get(move.id)
            effect=Effectiveness.calculate(meta.type,*right.pbTypes)
            score=meta.base_damage*effect*(left.pbTypes.include?(meta.type) ? 1.5 : 1)
            [-score,index]
          end
          legal.each do |_move,index|
            remember_turn(index)
            return if yield(index)
          end
          raise "native league fight menu refused all legal moves"
        elsif $blue_dragon_action==:trainer && @battle.battlers[0]&.species==:MEWTWO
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

  module ContinueInput
    def trigger?(key)
      if $blue_load_armed && !$blue_load_pressed && key==Input::USE
        $blue_load_pressed=true
        return true
      end
      super
    end
  end
  class RealContinueMenu < PokemonLoad_Scene
    def pbChoose(commands,index)
      raise "stock Continue did not show File A first" unless index==0 && commands[index]==" <- File A -> "
      $blue_load_armed=true
      begin
        selected=super
        raise "stock menu returned the wrong index" unless selected==index && $blue_load_pressed
        $blue_load_selected=true
        selected
      ensure
        $blue_load_armed=false
      end
    end
  end
  def self.cold_continue(profile)
    slot=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    holder=Module.new
    holder.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,holder)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    save_path=SaveData.get_full_path("File A")
    QA.require!(File.dirname(File.expand_path(save_path))==slot && File.basename(save_path)=="File A.rxdata" &&
      File.file?(save_path) && !File.symlink?(save_path) && SaveData.get_newest_save_slot=="File A",
      "stock Continue did not resolve the isolated File A")
    $blue_load_pressed=false
    $blue_load_armed=false
    $blue_load_selected=false
    Input.singleton_class.prepend(ContinueInput)
    PokemonLoadScreen.new(RealContinueMenu.new).pbStartLoadScreen
    state=$PokemonGlobal.blue_regions
    receipt=A.record(state)&.fetch("receipt")
    marks=state.fetch("field_events").fetch("UNOVA")
    pcs=receipt && A.owned.select { |mon| mon.personalID==receipt["personal_id"] && mon.species==:ZEKROM }
    QA.require!($blue_load_selected && QA.position==[4022,30,36] && receipt && receipt["species"]=="ZEKROM" &&
      receipt["storage"]=="box" && pcs.size==1 && !$player.party.include?(pcs.first) &&
      $PokemonGlobal.creditsPlayed && marks.include?(BlueUnovaCreditsDisplayQA::STAMP) &&
      !marks.any? { |m| m.include?("SECOND_DRAGON") } && !A.ready?(state),
      "native Continue lost captured identity, credits, or encounter gate")
    File.binwrite(File.join(profile,"continue.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\nFile A|ZEKROM|box|4022|30|36|1:0")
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
    QA.require!(infos.size==210 && [4022,4040,4045].all? { |id| infos.key?(id) } &&
      ![4055,4074].any? { |id| infos.key?(id) },"wrong native capture scope")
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
    BlueUnovaPostgameTrialQA.reg
    $blue_trial_battles=[]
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
        post=BlueUnovaPostgameTrialQA::POS.key?(t.name)
        expected=post ? BlueUnovaPostgameLeagueBW1::ROSTERS.fetch(t.name.downcase.to_sym) :
          (t.name=="N" ? BlueUnovaCastleFinaleBW1.n_party(chosen) : BlueUnovaCastleFinaleBW1::GHETSIS)
        raise "wrong native trainer roster" unless (post || ["N","Ghetsis"].include?(t.name)) &&
          BlueUnovaFinaleBattlesQA.rows(t)==expected
        File.binwrite($blue_finale_stage,"entered stock #{t.name} battle with #{t.party.first.species}")
        $blue_finale_active_trainer=[t.name,t.party.first.species,$player.party.first.species]
        $blue_finale_trace_tick=nil
        begin
          decision=super
        ensure
          $blue_finale_active_trainer=nil
        end
        File.binwrite($blue_finale_stage,"stock #{t.name} returned #{decision.inspect}")
        (post ? $blue_trial_battles : $blue_finale_battles)<<[t.name,decision,t.party.first.species]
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
    QA.path_to([47,20]).each { |direction| QA.step(direction) }
    $game_player.turn_up
    QA.require!(QA.position==[4040,47,20] && A.interact==false && F.fight(:n)==false &&
      $blue_menu_seen.empty? && battles.empty? && !state.key?(A::KEY),
      "the Castle choice or fight was reachable outside the proven anchor")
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
    holding=hold_in_box(captured)
    rival_dragon=(A::SPECIES-[selected]).fetch(0)
    $blue_finale_lines=[]
    def BlueUnovaFinaleBattlesQA.pbMessage(line); $blue_finale_lines<<line; end
    $blue_dragon_action=:trainer
    File.binwrite(progress,"Ghetsis early negative and native N battle")
    face_other([58,12],7)
    face_other([56,8],8)
    QA.require!($blue_finale_battles.empty? && $blue_finale_lines.empty?,"finale skipped N's battle")
    set_party_for_finale(false)
    face
    QA.require!($blue_finale_battles==[["N",2,rival_dragon]] && !flags["UNOVA"].include?(F::REMEMBER_N),
      "defeat against N advanced the finale")
    set_party_for_finale(true)
    face
    face
    QA.require!($blue_finale_battles==[["N",2,rival_dragon],["N",1,rival_dragon]] && flags["UNOVA"].include?(F::REMEMBER_N),
      "N repeated or failed to use the opposite dragon")
    File.binwrite(progress,"native Ghetsis battle and closing cue")
    set_party_for_finale(false,:ghetsis)
    face_other([58,12],7)
    QA.require!($blue_finale_battles.last==["Ghetsis",2,:COFAGRIGUS] && !flags["UNOVA"].include?(F::REMEMBER_G),
      "defeat against Ghetsis advanced the finale")
    set_party_for_finale(true,:ghetsis)
    face_other([58,12],7)
    face_other([58,12],7)
    face_other([56,8],8)
    face_other([56,8],8)
    QA.require!($blue_finale_battles==[["N",2,rival_dragon],["N",1,rival_dragon],["Ghetsis",2,:COFAGRIGUS],["Ghetsis",1,:COFAGRIGUS]] &&
      flags["UNOVA"].last(4)==[F::REMEMBER_N,F::REMEMBER_G,F::FINISHED,BlueUnovaCreditsDisplayQA::STAMP] &&
      $PokemonGlobal.creditsPlayed && $blue_finale_lines.size==2,
      "finale battles, order, or final cue were incomplete or duplicated")
    restore_to_party(captured,holding)
    File.binwrite(progress,"second encounter blocked before league")
    $blue_dragon_action=:catch
    face
    QA.require!(battles.size==3 && !state.key?(BlueUnovaPostgameReturnContract::CLAIM),
      "second dragon appeared before the first postgame League victory")
    E::LINKS.last(3).each { |edge| walk<<QA.cross(scene,edge) }
    QA.require!(walk.size==6 && walk.all? { |edge| edge.fetch("steps")>0 } &&
      QA.position==[4022,30,36] && battles.size==3 && A.record(state).fetch("receipt")==item &&
      !flags["UNOVA"].any? { |stamp| stamp.include?("SECOND_DRAGON") } &&
      (Dir.children(slot)-["Auto 1.rxdata"]).empty?,
      "capture duplicated, unlocked the second, or ended outside controlled profile")
    hold=hold_in_box(captured)
    $blue_dragon_action=:trainer
    post=BlueUnovaPostgameNativeProof.run(scene,state,item,profile)
    restore_to_party(captured,hold)
    BlueUnovaPostgameReturnProof.run(scene,state,item,captured,profile,post)

  ensure
    scene.dispose if scene
  end
end


# QA adapter for the distinct White BW1 postgame attempt. No map installs or event wiring here.
module BlueUnovaPostgameTrialQA
  Q=BlueMapIDComposedQA
  C=BlueUnovaPostgameReturnContract
  FIRST=BlueUnovaFirstDragonCaptureQA
  CLIMAX=BlueUnovaFinaleBattlesQA
  R=BlueUnovaPostgameLeagueBW1::ROSTERS
  POS={"SHAUNTAL"=>[4022,12,7],"GRIMSLEY"=>[4022,34,7],"CAITLIN"=>[4022,56,8],
    "MARSHAL"=>[4022,56,34],"ALDER"=>[4045,53,32]}.freeze
  TYPES=POS.keys.to_h { |actor| [actor,("UNOVA_QA_KANTO_POSTGAME_"+actor).to_sym] }.freeze

  def self.source_context
    return nil if $DEBUG || !$PokemonGlobal || !$PokemonGlobal.creditsPlayed
    combo=CLIMAX.state_with_real_receipt
    return nil unless combo
    state,rec=combo
    proof=rec.fetch("receipt")
    adventure=FIRST.adventure
    return nil unless C.first_valid?(state,proof,adventure,true)
    [state,proof,adventure]
  end

  def self.open
    return false unless Q.position==[4045,19,8]
    combo=source_context
    return false unless combo
    state,proof,adventure=combo
    @serial=(@serial || 0)+1
    next_attempt="#{adventure}:postgame:#{@serial}".freeze
    return false unless C.open(state,proof,adventure,next_attempt,true)
    @attempt=next_attempt
    true
  end

  def self.row(state,adventure)
    return nil unless @attempt
    value=C.active(state,adventure,@attempt)
    value if value && C::MEMBERS.all? { |name| POS.key?(name) }
  end

  def self.return_to_plaza
    return false unless Q.position==[4022,30,54]
    combo=source_context
    return false unless combo
    state,_proof,adventure=combo
    C.abandon(state,adventure,@attempt) if @attempt
    true
  end

  def self.open_annex
    return false unless Q.position==[4022,30,38]
    combo=source_context
    return false unless combo
    state,_proof,adventure=combo
    current=row(state,adventure)
    current && current.fetch("wins").sort==C::MEMBERS.sort
  end

  def self.reg
    TYPES.each_with_index do |(actor,id),i|
      GameData::TrainerType.register({id:id,real_name:actor.capitalize,gender:([0,2].include?(i) ? 1 : 0),base_money:0,skill_level:32})
    end
  end

  def self.play(actor)
    return false if @busy || !$game_player || $game_player.direction!=8 || !$player ||
      $player.able_pokemon_count<1 || Q.position!=POS[actor]
    combo=source_context
    return false unless combo
    state,proof,adventure=combo
    current=row(state,adventure)
    return false unless current && current.fetch("first_id")==proof.fetch("personal_id")
    wins=current.fetch("wins")
    forbidden=actor=="ALDER" ? wins.sort!=C::MEMBERS.sort : wins.include?(actor)
    return false if forbidden
    expected=R.fetch(actor.downcase.to_sym)
    trainer=CLIMAX.team(actor,expected,TYPES.fetch(actor))
    Q.require!(CLIMAX.rows(trainer)==expected,"native rematch trainer roster changed for #{actor}")
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      decision=TrainerBattle.start_core(trainer)
      now=source_context
      return false unless now && now[0].equal?(state) && now[1]==proof && now[2]==adventure
      return C.record(state,adventure,@attempt,actor,:win) if decision==1
      C.record(state,adventure,@attempt,actor,:defeat) if decision==2
      false
    ensure
      @busy=false
    end
  end
end

# Applies only to the disposable postgame composition; no production map or event wiring.
module BlueUnovaPostgameReturnQA
  T=BlueUnovaPostgameTrialQA
  C=BlueUnovaPostgameReturnContract
  A=BlueUnovaFirstDragonCaptureQA
  Q=BlueMapIDComposedQA
  ANCHOR=C::ANCHOR
  def self.owned_once?(proof)
    return false unless proof.is_a?(Hash)
    A.owned.count { |mon| mon.personalID==proof["personal_id"] && mon.species.to_s==proof["species"] }==1
  end

  def self.return_to_hub
    return false unless Q.position==[4045,53,44]
    bundle=T.source_context
    return false unless bundle
    state,first,adventure=bundle
    # Anchor is the eventual destination. This check does not start any encounter.
    !C.eligible_other(state,first,adventure,ANCHOR,owned_once?(first)).nil?
  end

  def self.interact
    return false if @busy || Q.position!=ANCHOR || !$game_player || $game_player.direction!=8 ||
      !$player || !$PokemonStorage || $player.able_pokemon_count<1 ||
      ($player.party_full? && $PokemonStorage.full?)
    bundle=T.source_context
    return false unless bundle
    state,first,adventure=bundle
    species=C.eligible_other(state,first,adventure,Q.position,owned_once?(first))
    return false unless species && GameData::Species.exists?(species.to_sym)
    chosen=Pokemon.new(species.to_sym,50)
    before=A.owned
    pid=chosen.personalID
    return false if before.any? { |mon| mon.personalID==pid }
    @busy=true
    begin
      setBattleRule("single","canlose","outcomeVar",0)
      result=WildBattle.start_core(chosen)
      return false unless result==4 && Q.position==ANCHOR
      after=T.source_context
      matches=A.owned.select { |mon| mon.personalID==pid && mon.species==chosen.species }
      return false unless after && after[0].equal?(state) && after[1]==first && after[2]==adventure &&
        matches.size==1 && matches.first.equal?(chosen) && !before.include?(chosen)
      dest=$player.party.include?(chosen) ? "party" : "box"
      proof={"species"=>species,"personal_id"=>pid,"adventure"=>adventure.dup,"anchor"=>ANCHOR.dup,"storage"=>dest}
      C.commit_second(state,first,adventure,Q.position,proof,owned_once?(first),owned_once?(proof))
    ensure
      @busy=false
    end
  end

  def self.talk
    return BlueUnovaFirstDragonEventQA.talk unless T.source_context
    interact
  end
end

module BlueUnovaPostgameNativeProof
  Q=BlueMapIDComposedQA
  T=BlueUnovaPostgameTrialQA
  C=BlueUnovaPostgameReturnContract
  ENTRY={"source"=>4045,"event"=>10,"threshold"=>[19,8],"destination"=>4022,"arrival"=>[30,52]}.freeze
  EXIT={"source"=>4022,"event"=>10,"threshold"=>[30,54],"destination"=>4045,"arrival"=>[19,9]}.freeze
  ANNEX={"source"=>4022,"event"=>20,"threshold"=>[30,38],"destination"=>4045,"arrival"=>[53,43]}.freeze
  PATHS=[
    [[24,39],[7,17],[6,18],[24,40]],[[28,39],[26,18],[25,19],[28,40]],
    [[32,39],[48,19],[47,20],[32,40]],[[36,39],[48,46],[47,47],[36,40]]
  ].each_with_index.map { |(door,a,back,b),i| [
    {"source"=>4022,"event"=>2+i,"threshold"=>door,"destination"=>4022,"arrival"=>a},
    {"source"=>4022,"event"=>6+i,"threshold"=>back,"destination"=>4022,"arrival"=>b}] }.freeze
  DEX=%i[ARCEUS MEW MEWTWO MEW ARCEUS].freeze
  MOVES=[
    %i[DARKPULSE SHADOWBALL AURASPHERE ICEBEAM],
    %i[AURASPHERE DAZZLINGGLEAM ENERGYBALL ICEBEAM],
    %i[SHADOWBALL DARKPULSE AURASPHERE DAZZLINGGLEAM],
    %i[PSYCHIC DAZZLINGGLEAM SHADOWBALL ENERGYBALL],
    %i[FLAMETHROWER ICEBEAM AURASPHERE DAZZLINGGLEAM]
  ].freeze
  def self.face(id,win)
    actor=T::POS.keys.fetch(id)
    p=Pokemon.new(win ? DEX.fetch(id) : :MAGIKARP,win ? 100 : 2)
    p.moves.replace((win ? MOVES.fetch(id) : [:SPLASH]).map { |move| Pokemon::Move.new(move) })
    if win
      GameData::Stat.each_main { |stat| p.iv[stat.id]=31 }
      p.ev[:SPECIAL_ATTACK]=252
      p.ev[:SPEED]=252
      p.ev[:HP]=4
      p.calc_stats
      p.heal
      p.item=:EXPERTBELT
    else
      p.hp=1
    end
    $player.party.replace([p])
    Q.path_to(T::POS.fetch(actor).drop(1)).each { |d| Q.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    event=30+id
    Q.require!($game_map.events.fetch(event).starting,"rematch actor not reachable: #{actor}")
    it=Q.start_interpreter(event)
    expiry=System.uptime+180
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<expiry,"rematch moved or stalled: #{actor}")
      Graphics.update if it.running?
    end
  end
  def self.run(scene,state,first,profile)
    list=[]
    File.binwrite($blue_finale_stage,"distinct postgame entry")
    Q.require!(!state.key?(C::ACTIVE) && !state.key?(C::SEALED),"first Elite carried over into postgame")
    list<<Q.cross(scene,EXIT)
    list<<Q.cross(scene,ENTRY)
    old=state.fetch(C::ACTIVE).fetch("attempt")
    Q.start_door(ANNEX)
    it=Q.start_interpreter(20)
    limit=System.uptime+6
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<limit,"the first attempt opened Alder before any wins")
      Graphics.update if it.running?
    end
    Q.step(2)
    list<<Q.cross(scene,PATHS[0].first)
    face(0,false)
    Q.require!($blue_trial_battles.map { |a| a[0,2] }==[["SHAUNTAL",2]] && !state.key?(C::ACTIVE),"defeat did not invalidate early postgame attempt")
    list<<Q.cross(scene,PATHS[0].last)
    list<<Q.cross(scene,EXIT)
    list<<Q.cross(scene,ENTRY)
    fresh=state.fetch(C::ACTIVE).fetch("attempt")
    Q.require!(fresh!=old && state[C::ACTIVE]["wins"].empty?,"rematch reused the previous attempt")
    order=[2,0,3,1]
    order.each do |id|
      actor=C::MEMBERS.fetch(id)
      list<<Q.cross(scene,PATHS.fetch(id).first)
      face(id,true)
      Q.require!($blue_trial_battles.last[0,2]==[actor,1] && state.fetch(C::ACTIVE).fetch("wins").include?(actor),
        "missing native postgame win for #{actor}: #{$blue_trial_battles.inspect}")
      list<<Q.cross(scene,PATHS.fetch(id).last)
    end
    Q.require!(!state.key?(C::SEALED) && C.eligible_other(state,first,first.fetch("adventure"),C::ANCHOR,true).nil?,
      "four members alone recorded Alder or opened the second dragon")
    list<<Q.cross(scene,ANNEX)
    face(4,true)
    seal=state.fetch(C::SEALED)
    Q.require!($blue_trial_battles.map { |a| a[0,2] }==[["SHAUNTAL",2],*order.map { |id| [C::MEMBERS.fetch(id),1] },["ALDER",1]] &&
      seal.fetch("attempt")==fresh && seal.fetch("adventure")==first.fetch("adventure") &&
      seal.fetch("first_id")==first.fetch("personal_id") && seal.fetch("wins")==order.map { |id| C::MEMBERS.fetch(id) } &&
      !state.key?(C::ACTIVE) && !state.key?(C::CLAIM) && list.length==15 &&
      list.all? { |leg| leg.fetch("steps")>0 },"postgame proof, native transfers or same-attempt seal mismatch")
    list.size
  end
end

module BlueUnovaPostgameReturnProof
  A=BlueUnovaFirstDragonCaptureQA
  T=BlueUnovaPostgameTrialQA
  R=BlueUnovaPostgameReturnQA
  C=BlueUnovaPostgameReturnContract
  E=BlueUnovaCastleEmptyGate
  F=BlueUnovaFirstDragonReceiptQA
  Q=BlueMapIDComposedQA
  RETURN={"source"=>4045,"event"=>20,"threshold"=>[53,44],"destination"=>4022,"arrival"=>[30,37]}.freeze
  def self.run(scene,state,first,captured,profile,transfers)
    File.binwrite($blue_finale_stage,"sealed Alder return at original Castle point")
    name=first.fetch("species")
    other=(C::LEGENDS-[name]).fetch(0)
    adventure=first.fetch("adventure")
    another=first.merge("personal_id"=>first.fetch("personal_id")^1)
    Q.require!(C.eligible_other(state,first,"other-"+adventure,C::ANCHOR,true).nil? &&
      C.eligible_other(state,another,adventure,C::ANCHOR,true).nil? &&
      C.eligible_other(state,first,adventure,C::ANCHOR,false).nil?,"postgame seal migrated to the wrong save or Pokemon")
    trip=[Q.cross(scene,RETURN)]
    E::LINKS.first(3).each { |edge| trip<<Q.cross(scene,edge) }
    Q.require!(Q.position==[4040,47,20] && R.interact==false,"second dragon opened outside the initial capture point")
    mon=Pokemon.new(:MEWTWO,100)
    mon.moves.replace([Pokemon::Move.new(name=="RESHIRAM" ? :ICEBEAM : :EARTHPOWER)])
    team=[mon]
    if name=="RESHIRAM"
      team<<captured
      team.concat(Array.new(4) { Pokemon.new(:PIDGEY,5) })
    end
    $player.party.replace(team)
    trace=$blue_wild_receipts
    started=trace.size
    $blue_dragon_action=:flee
    F.face
    Q.require!(trace.last[0]==other.to_sym && trace.last[2]==3 && !state.key?(C::CLAIM),"flee counted as a second catch")
    $blue_dragon_action=:ko
    F.face
    Q.require!(trace.last[0]==other.to_sym && trace.last[2]==1 && !state.key?(C::CLAIM),"KO counted as a second catch")
    Q.require!($bag.quantity(:MASTERBALL)>0 || $bag.add_all(:MASTERBALL,1),"scratch capture ball absent")
    $blue_dragon_action=:catch
    F.face
    claim=state.fetch(C::CLAIM)
    expected=name=="RESHIRAM" ? "box" : "party"
    Q.require!(claim.fetch("species")==other && claim.fetch("storage")==expected && claim.fetch("anchor")==C::ANCHOR &&
      claim.fetch("personal_id")==trace.last[1] && claim.fetch("personal_id")!=first.fetch("personal_id") &&
      trace.drop(started).map { |row| row[2] }==[3,1,4] && R.owned_once?(first) && R.owned_once?(claim),
      "the opposite dragon was not captured and stored exactly once")
    F.face
    Q.require!(trace.size==started+3 && state.fetch(C::CLAIM)==claim,"second encounter repeated")
    E::LINKS.last(3).each { |edge| trip<<Q.cross(scene,edge) }
    Q.require!(Q.position==[4022,30,36] && transfers==15 && trip.size==7 &&
      trip.all? { |leg| leg.fetch("steps")>0 },"postgame Castle return or safe exit failed")
    slot=File.realpath(File.join(profile,"saves"))
    save=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(save))==slot && File.basename(save)=="File A.rxdata" &&
      !File.exist?(save) && Game.save("File A",safe:true),"postgame save must be a fresh disposable File A")
    File.binwrite(File.join(profile,"proof.txt"),adventure+"\n#{name}|#{first.fetch("storage")}|#{other}|#{expected}|2:1:1:1:1:1|3:1:4|22")
  end

  def self.cold(profile)
    slot=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.basename(file)=="File A.rxdata" &&
      File.file?(file) && !File.symlink?(file),"only the disposable File A may reopen")
    data=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(data),"wrong native File A format")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    state,first,adventure=T.source_context
    claim=state.fetch(C::CLAIM)
    seal=state.fetch(C::SEALED)
    name=ENV.fetch("BLUE_UNOVA_FIRST_DRAGON")
    expected=name=="RESHIRAM" ? "box" : "party"
    other=(C::LEGENDS-[name]).fetch(0)
    q=A.owned.find { |p| p.personalID==claim.fetch("personal_id") }
    f=A.owned.find { |p| p.personalID==first.fetch("personal_id") }
    Q.require!(name==first.fetch("species") && other==claim.fetch("species") && claim.fetch("storage")==expected &&
      claim.fetch("adventure")==adventure && seal.fetch("first_id")==first.fetch("personal_id") &&
      seal.fetch("champion")=="ALDER" && claim.fetch("anchor")==C::ANCHOR &&
      R.owned_once?(first) && R.owned_once?(claim) && Q.position==[4022,30,36] &&
      $player.party.include?(f)==(first.fetch("storage")=="party") && $player.party.include?(q)==(expected=="party") &&
      C.eligible_other(state,first,adventure,C::ANCHOR,true).nil?,"cold reentry lost ownership, destination, or unique return")
    File.binwrite(File.join(profile,"reload.txt"),adventure+"\n#{name}|#{first.fetch("storage")}|#{other}|#{expected}|1:1:0")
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
  root=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
  if ENV["BLUE_UNOVA_POSTGAME_RELOAD"]=="1"
    BlueUnovaPostgameReturnProof.cold(root)
  else
    BlueUnovaFirstDragonReceiptQA.prove(root)
  end
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
