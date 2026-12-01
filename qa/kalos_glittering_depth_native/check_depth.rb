# Actual Flare battles and native fossil Bag receipt in a hosted scratch profile.
module KalosGlitteringDepthWindowsProof
  MARKER="KALOS_GLITTERING_DEPTH_NATIVE_OK:LOWER_SINGLE_NATIVE_PARTNER_DOUBLE_FOSSIL_ONCE"
  SEQUENCE=%w[P G L Q H C F S J N R X].freeze
  EVENTS=[802,803,801,801,803,802,802,802,803,803,803,803].freeze
  MAPS=%w[CINTILANTE_ESCAVACAO CINTILANTE_GALERIA R09 AMBRETTE].freeze
  COUNTS=SEQUENCE.to_h { |name| [name,1] }.merge("W"=>158,"T"=>4).freeze
  ARITY=SEQUENCE.to_h { |name| [name,5] }.merge("W"=>4,"T"=>9).freeze
  FLARE=:BLUE_KALOS_GLITTERING_FLARE
  FLARE_F=:BLUE_KALOS_GLITTERING_FLARE_F
  SOURCES={lower:[[FLARE_F,"Recruta",2]],pair:[[FLARE,"Recruta",3],[FLARE_F,"Recruta",4]]}.freeze
  AUTHORED={lower:[[:GULPIN,18],[:ELECTRIKE,18]],pair:[[:SCRAGGY,20],[:CROAGUNK,20]]}.freeze
  ALLY=[[:ESPURR,18],[:ABSOL,18],[:BRAIXEN,20]].freeze
  FAMILIES={lower:[[:GULPIN,:SWALOT],[:ELECTRIKE,:MANECTRIC]],
            pair:[[:SCRAGGY,:SCRAFTY],[:CROAGUNK,:TOXICROAK]]}.freeze
  ACTIVE_SPECIES_MOVE={
    GULPIN: :PSYCHIC, SWALOT: :PSYCHIC, ELECTRIKE: :DRAGONCLAW, MANECTRIC: :DRAGONCLAW,
    SCRAGGY: :AERIALACE, SCRAFTY: :AERIALACE, CROAGUNK: :PSYCHIC, TOXICROAK: :PSYCHIC
  }.freeze
  LOADED=[]
  BATTLES=[]

  def self.check(ok,msg); raise "Kalos Glittering depth QA: #{msg}" unless ok; end
  def self.mode; @mode; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end

  # Observers only: existing call/return values, rules, partner and coordinates
  # stay under the native engine and authored regional script.
  module PairGuardWitness
    def pair_context?(*args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("pair_context",result)
      result
    end
    def ally_ready?(*args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("ally_ready",result)
      result
    end
    def registered_ally?(*args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("registered_ally",result)
      result
    end
    def pbRegisterPartner(*args)
      KalosGlitteringDepthWindowsProof.observe("register_before",args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("register_after",nil)
      result
    end
    def pbDeregisterPartner(*args)
      KalosGlitteringDepthWindowsProof.observe("deregister_before",nil)
      result=super
      KalosGlitteringDepthWindowsProof.observe("deregister_after",nil)
      result
    end
    def setBattleRule(*args)
      KalosGlitteringDepthWindowsProof.observe("set_rules_before",args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("set_rules_after",nil)
      result
    end
  end

  def self.snapshot
    partner=$PokemonGlobal.partner
    event=$game_player.pbFacingEvent(true)
    {
      at: at, facing_dir: $game_player.direction,
      facing_event: event && [event.id,event.map_id,event.x,event.y],
      partner: (partner.is_a?(Array) ? [partner.length,partner[0,3],
        (partner[3].is_a?(Array) ? partner[3].length : partner[3].class.name),
        partner[4].class.name,partner.object_id] : partner.class.name),
      rules: $game_temp.battle_rules.keys.map(&:to_s).sort,
      able: $player.able_pokemon_count
    }
  end

  def self.observe(label,result)
    return unless @mode==:pair
    trace("PAIR_#{label.upcase} result=#{result.inspect} state=#{snapshot.inspect}")
  end

  module SourceWitness
    def start_core(*args)
      KalosGlitteringDepthWindowsProof.observe("trainer_core_before",args)
      result=super
      KalosGlitteringDepthWindowsProof.observe("trainer_core_after",result)
      result
    end
    def generate_foes(*args)
      stage=KalosGlitteringDepthWindowsProof.mode
      return super unless stage
      KalosGlitteringDepthWindowsProof.check(SOURCES.key?(stage),"unexpected trainer start on refusal/repeat")
      teams,_items,party,_entries=result=super
      native=teams.map { |source| [source.trainer_type,source.name,source.version] }
      roster=party.compact.map { |p| [p.species,p.level] }
      LOADED << [stage,native,roster]
      KalosGlitteringDepthWindowsProof.trace("EXCAVATION_TRAINER_SOURCE #{LOADED.last.inspect}")
      KalosGlitteringDepthWindowsProof.check(native==SOURCES.fetch(stage) && roster==AUTHORED.fetch(stage),
        "wrong authored native trainer loader")
      result
    end
  end

  module SceneSelection
    def create_battle_scene
      scene=super
      stage=KalosGlitteringDepthWindowsProof.mode
      return scene unless stage
      KalosGlitteringDepthWindowsProof.check(SOURCES.key?(stage) && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual native battle scene unavailable or unexpected")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @qa_stage=KalosGlitteringDepthWindowsProof.mode
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      effective=@qa_foes.map { |p| [p.species,p.level,p.hp] }
      KalosGlitteringDepthWindowsProof.trace("EXCAVATION_EFFECTIVE #{@qa_stage} #{effective.inspect}")
      family=FAMILIES.fetch(@qa_stage)
      KalosGlitteringDepthWindowsProof.check(battle.decision==0 && @qa_foes.length==2 &&
        @qa_foes.each_with_index.all? { |p,i| p.hp>0 && family.fetch(i).include?(p.species) },
        "wrong native foe identity or initial HP")
      if @qa_stage==:pair
        registration=$PokemonGlobal.partner
        profile=BlueKalosGlittering.ally_profile(BlueKalosGlittering.flags,$player)
        allies=battle.allSameSideBattlers(0).reject { |b| battle.pbOwnedByPlayer?(b.index) }
        KalosGlitteringDepthWindowsProof.trace("NATIVE_ALLY #{[profile,registration && registration[0,2],allies.map(&:index),allies.map(&:species)].inspect}")
        KalosGlitteringDepthWindowsProof.check(!battle.singleBattle? && [battle.pbSideSize(0),battle.pbSideSize(1)]==[2,2] &&
          profile && registration && BlueKalosGlittering.registered_ally?(registration,profile) &&
          registration[3].map { |p| [p.species,p.level] }.tally==ALLY.tally && allies.length==1 &&
          registration[3].any? { |p| p.equal?(allies.first.pokemon) } && battle.allOtherSideBattlers(0).length==2,
          "partner was not a real AI-controlled side of the native double")
      else
        KalosGlitteringDepthWindowsProof.check(battle.singleBattle? && $PokemonGlobal.partner.nil?,"wrong lower single battle")
      end
    end
    def pbCommandMenu(idx,*)
      KalosGlitteringDepthWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated input attempted to control the native ally")
      0
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Flare battle choice"; end
    def pbChooseTarget(idx,target_data,*)
      KalosGlitteringDepthWindowsProof.check(@qa_stage==:pair && @battle.pbOwnedByPlayer?(idx) &&
        target_data.num_targets==1,"unexpected double-battle target type")
      target=@battle.allOtherSideBattlers(idx).min_by(&:index)
      KalosGlitteringDepthWindowsProof.check(target,"no living native opposing battler selected")
      target.index
    end
    def pbFightMenu(idx,_mega=false)
      foe=@battle.allOtherSideBattlers(idx).min_by(&:index)
      wanted=ACTIVE_SPECIES_MOVE.fetch(foe.species)
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==wanted }
      KalosGlitteringDepthWindowsProof.check(pick && (@qa_inputs+=1)<=16 && yield(pick),"native fight command did not register")
    end
    def pbEndBattle(result)
      BATTLES << [@qa_stage,result,@battle.decision,@qa_inputs,@qa_foes.map(&:hp)]
      KalosGlitteringDepthWindowsProof.trace("EXCAVATION_COMBAT_END #{BATTLES.last.inspect}")
      super
    end
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_GLITTERING_DEPTH_OVERLAY"))
    check(File.basename(root)=="kalos-glittering-depth-native-overlay" && !defined?(BlueKalosGlittering),"detached profile required")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    manifest=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=manifest.fetch("ids")
    check(ids.length==31 && ids.values.uniq.length==31 && manifest["transfers"]==MAPS &&
      manifest["walk"]==COUNTS && manifest["start"]==[ids["CINTILANTE_GALERIA"],25,1] && !ids.key?("CYLLAGE"),
      "wrong authored excavation manifest")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native excavation itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    actors=rows.select { |op,_| SEQUENCE.include?(op) }
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS[key] } &&
      actors.map(&:first)==SEQUENCE && actors.map { |_,row| [row[0],row[3]] }==
        EVENTS.map { |ev| [ids["CINTILANTE_ESCAVACAO"],ev] } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |key| ids.fetch(key) },
      "wrong authored transfers or native event order")
    load File.join(root,"movement_qa.rb")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb].each do |p|
      load File.join(root,p)
    end
    install_message_witness
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral official base didn't start")
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass passability or battle")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous BUG proof unavailable")
    flags=BlueKalosOpening.flags
    flags.merge!("starter"=>"CHESPIN","sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","shabboneau_briefed"=>true,
                 "palace_flute_loan"=>true,"r07_snorlax_result"=>"defeated")
    check(BlueKalosGlittering.flags.equal?(flags) && !BlueKalosGlittering.ready? &&
          !BlueKalosGlittering.deep_open? && flags.keys.none? { |key| key.start_with?("glittering_") },
          "local proof came with fixture progress")
    # The precise entrance victory was obtained in hosted run 46644514334.
    flags["glittering_flare_entrance"]=true
    trace("PREVIOUS_HOSTED_ENTRANCE_WIN_SEEDED_ONLY")
    $player.party.clear
    lead=Pokemon.new(:DRAGONITE,100)
    %i[PSYCHIC DRAGONCLAW AERIALACE].each { |move| lead.learn_move(move) }
    $player.party<<lead
    check(BlueKalosGlittering.deep_open? && $PokemonGlobal.partner.nil? &&
       $game_temp.battle_rules.empty? && fossil_counts==[0,0],"bad detached progression prestate")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_glittering.txt"),"native PBS incomplete")
      Compiler.send("compile_#{kind}",*paths)
    end
    SOURCES.each do |key,sources|
      native=sources.flat_map { |src| GameData::Trainer.get(*src).pokemon.map { |p| [p[:species],p[:level]] } }
      check(native==AUTHORED.fetch(key),"native compiled Flare PBS mismatch")
    end
    profile=$player.female? ? [:BLUE_KALOS_GLITTERING_CA,"Calem",0] : [:BLUE_KALOS_GLITTERING_SE,"Serena",0]
    check(BlueKalosGlittering.ally_profile(flags,$player)==profile &&
       GameData::Trainer.get(*profile).pokemon.map { |p| [p[:species],p[:level]] }.tally==ALLY.tally,"native compiled ally roster mismatch")
    BlueKalosGlittering.singleton_class.prepend(PairGuardWitness)
    TrainerBattle.singleton_class.prepend(SourceWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelection)
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    checkpoint=BlueRegionalRespawn.checkpoint
    check(checkpoint[0,3]==[ids["CENTRO"],7,5],"checkpoint prestate missing")
    home=manifest["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    native=KalosConnectingWindowsProof
    marker=BlueKalosGlittering::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"unexpected preexisting local readiness")
    File.open(marker,"wx") { |f| f.write(BlueKalosGlittering::READY_VALUE) }
    check(BlueKalosGlittering.ready?,"detached readiness not recognized")
    scene,old=Scene_Map.new,$scene
    visits=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"coordinate continuity lost before #{op}")
        case op
        when "W" then native.walk(scene,*row)
        when "T"
          native.transfer(scene,row)
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        else
          event(scene,native,row,op,flags,profile)
          check(BlueRegionalRespawn.checkpoint==checkpoint,"NPC or fight modified unrelated Santalune checkpoint")
        end
      end
    ensure
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==4 && at==[ids["AMBRETTE"],33,14] && BlueRegionalRespawn.checkpoint==checkpoint &&
      !BlueKalosGlittering.ready? && fossil_counts==[1,0] && $PokemonGlobal.partner.nil? &&
      $game_temp.battle_rules.empty? && $player.party==[lead],"wrong return or transient state leaked")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.fossil_counts; %i[JAWFOSSIL SAILFOSSIL].map { |id| $bag.quantity(id) }; end

  def self.install_message_witness
    runtime=BlueKalosGlittering
    original=runtime.method(:pbReceiveItem)
    check(original.owner==Object,"unexpected native reward implementation owner")
    runtime.singleton_class.attr_accessor :fixture_messages,:fixture_prompts,:fixture_choices,:fixture_next_choice,
      :fixture_confirm,:fixture_receipts,:fixture_reward_ui
    runtime.fixture_messages=[]
    runtime.fixture_prompts=[]
    runtime.fixture_choices=[]
    runtime.fixture_receipts=[]
    runtime.fixture_reward_ui=[]
    def runtime.pbMessage(text,options=nil,*)
      fixture_messages << text
      return nil unless options
      fixture_choices << options
      fixture_next_choice
    end
    def runtime.pbConfirmMessage(text,*)
      fixture_prompts << text
      fixture_confirm
    end
    runtime.define_singleton_method(:pbReceiveItem) do |id,quantity=1|
      KalosGlitteringDepthWindowsProof.check(KalosGlitteringDepthWindowsProof.mode==:reward &&
        id==:JAWFOSSIL && quantity==1 && fixture_receipts.empty?,"unexpected, repeated or early fossil delivery")
      before=$bag.quantity(id)
      messages=fixture_messages.length
      real=original.call(id,quantity)
      self.fixture_reward_ui=fixture_messages.drop(messages)
      fixture_receipts << [id,quantity,before,$bag.quantity(id),real]
      real
    end
  end

  def self.event(scene,native,row,op,flags,profile)
    runtime=BlueKalosGlittering
    prev=runtime.fixture_prompts.length
    runtime.fixture_next_choice=op=="J" ? 2 : 0
    runtime.fixture_confirm=%w[F R].include?(op)
    @mode={"L"=>:lower,"F"=>:pair,"R"=>:reward}.fetch(op,:deny)
    observe("event_before",row)
    if SOURCES.key?(@mode)
      actual_battle(scene,native,row)
    else
      native.action(scene,row)
    end
    observe("event_after",row)
    check(at==row[0,3],"event #{op} moved player: expected=#{row[0,3].inspect} actual=#{at.inspect}")
    check($PokemonGlobal.partner.nil?,"event #{op} leaked partner: #{snapshot.fetch(:partner).inspect}")
    check($game_temp.battle_rules.empty?,"event #{op} leaked rules: #{snapshot.fetch(:rules).inspect}")
    if %w[P G L Q H C].include?(op)
      check(!flags.key?(runtime::PAIR_WIN) && !flags.key?(runtime::NATIVE_ALLY_WIN) && !flags.key?("glittering_fossil") &&
        fossil_counts==[0,0] && runtime.fixture_receipts.empty?,"pair/reward progressed too early")
    end
    case op
    when "P","G"
      check(LOADED.empty? && BATTLES.empty? && prev==0 && runtime.fixture_choices.empty? && runtime.fixture_prompts.empty? &&
        !flags.key?("glittering_flare_lower"),"pair or fossil prompted before lower battle")
      trace(op=="P" ? "PAIR_REFUSES_WITHOUT_LOWER_WIN" : "SCIENTIST_REFUSES_WITHOUT_LOWER_OR_PAIR_WINS")
    when "L"
      check(LOADED.map(&:first)==[:lower] && won?(0,:lower) && flags["glittering_flare_lower"]==true,
        "lower battle did not truly win")
      trace("LOWER_FLARE_NATIVE_WIN")
    when "Q","H","C"
      check(LOADED.map(&:first)==[:lower] && BATTLES.length==1 && flags["glittering_flare_lower"]==true &&
        runtime.fixture_choices.empty? && runtime.fixture_prompts.length==prev+(op=="C" ? 1 : 0),
        "lower rematch, premature fossil, or canceled partner battle")
      trace({"Q"=>"LOWER_NO_REMATCH","H"=>"SCIENTIST_REFUSES_WITHOUT_PAIR_WIN","C"=>"PAIR_DIALOG_DECLINED_NO_BATTLE"}[op])
    when "F","S"
      check(LOADED.map(&:first)==[:lower,:pair] && BATTLES.length==2 && won?(1,:pair) &&
        flags[runtime::PAIR_WIN]==true && flags[runtime::NATIVE_ALLY_WIN]=="#{profile[1]}:#{profile[2]}" &&
        runtime.fixture_prompts.length==prev+(op=="F" ? 1 : 0) &&
        fossil_counts==[0,0] && !flags.key?("glittering_fossil"),"double result or partner scope incorrect")
      trace(op=="F" ? "NATIVE_PAIR_WIN_WITH_NATIVE_ALLY_CLEANUP" : "NATIVE_PAIR_NO_REMATCH")
    when "J","N"
      check(runtime.fixture_choices.length==(op=="J" ? 1 : 2) && runtime.fixture_choices.last.length==3 &&
        runtime.fixture_prompts.length==prev+(op=="N" ? 1 : 0) && !flags.key?("glittering_fossil") &&
        fossil_counts==[0,0] && runtime.fixture_receipts.empty?,"postpone/confirmation granted fossil early")
      trace(op=="J" ? "SCIENTIST_POSTPONE_NO_BAG_DELIVERY" : "SCIENTIST_CONFIRMATION_NO_BAG_DELIVERY")
    when "R","X"
      check(runtime.fixture_receipts==[[:JAWFOSSIL,1,0,1,true]] && runtime.fixture_reward_ui.length==2 &&
        runtime.fixture_choices.length==3 && flags["glittering_fossil"]=="JAWFOSSIL" && fossil_counts==[1,0] &&
        runtime.fixture_prompts.length==prev+(op=="R" ? 1 : 0),"native fossil Bag delivery was incorrect or duplicated")
      trace(op=="R" ? "NATIVE_RECEIVE_JAW_FOSSIL_ONE" : "SCIENTIST_REPEAT_NO_DUPLICATE")
    end
  ensure
    @mode=nil
  end

  def self.won?(index,stage)
    result=BATTLES[index]
    result && result[0,3]==[stage,1,1] && result[3]>0 && result[4]==[0,0]
  end

  def self.actual_battle(scene,native,row)
    e=native.event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"authored Flare event did not start")
    due=System.uptime+120
    loop do
      native.frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"battle event did not return")
    end
  end
end
