# Authentic second Prism quiz question and Estel battle.
module KalosPrismSecondQuizWindowsProof
  MARKER="KALOS_WINDOWS_PRISM_SECOND_QUIZ_NATIVE_OK:FIRST_RECEIPT_THIRD_DENIED_CANCEL_ESTEL_KO_PAYOUT_ONCE_RETURN"
  COUNTS={"W"=>70,"T"=>2,"O"=>1,"C"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[TORRE_PRISMA_ENTRADA TORRE_PRISMA_QUIZ].freeze
  def self.check(ok,msg); raise "Kalos Prism Second Quiz QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "F"=>:estel }.freeze
  ATTACKS={RAICHU: :PSYSTRIKE}.freeze
  LOADED=[]; OUTCOMES=[]; PAYOUT_MESSAGES=[]

  def self.mode; @mode; end
  def self.expected; @expected; end
  def self.completed; @completed; end
  def self.battle_action?; EXPECTED_KEYS.key?(@mode); end
  def self.identity; @identity; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.gender,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosPrismSecondQuizWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosPrismSecondQuizWindowsProof.trace("PRISM_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Prism quiz battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosPrismSecondQuizWindowsProof.mode
      return super unless stage
      KalosPrismSecondQuizWindowsProof.check(KalosPrismSecondQuizWindowsProof.battle_action? && LOADED.length==KalosPrismSecondQuizWindowsProof.completed,"unexpected or repeated Prism quiz fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosPrismSecondQuizWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosPrismSecondQuizWindowsProof.trace("PRISM_ESTEL_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosPrismSecondQuizWindowsProof.check(identity==[KalosPrismSecondQuizWindowsProof.identity] && raw==KalosPrismSecondQuizWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosPrismSecondQuizWindowsProof.mode
      return scene unless stage
      KalosPrismSecondQuizWindowsProof.check(KalosPrismSecondQuizWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @actions=0
      KalosPrismSecondQuizWindowsProof.trace("PRISM_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosPrismSecondQuizWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosPrismSecondQuizWindowsProof.party_rows(@foes)==KalosPrismSecondQuizWindowsProof.expected && @foes.length==KalosPrismSecondQuizWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosPrismSecondQuizWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosPrismSecondQuizWindowsProof.trace("PRISM_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosPrismSecondQuizWindowsProof.trace("PRISM_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosPrismSecondQuizWindowsProof.trace("PRISM_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosPrismSecondQuizWindowsProof.trace("PRISM_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text==_INTL("You got ${1} for winning!",2_100.to_s_formatted)
      answer=super
      KalosPrismSecondQuizWindowsProof.trace("PRISM_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Prism quiz battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosPrismSecondQuizWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosPrismSecondQuizWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosPrismSecondQuizWindowsProof.trace("PRISM_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosPrismSecondQuizWindowsProof.check(pick && @actions<=16,"invalid or repeated native Prism quiz command")
      chosen=yield(pick)
      KalosPrismSecondQuizWindowsProof.check(chosen,"native Prism scene rejected #{attack} for #{foe.species}")
      KalosPrismSecondQuizWindowsProof.trace("PRISM_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosPrismSecondQuizWindowsProof.trace("PRISM_ESTEL_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_PRISM_SECOND_QUIZ_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/prism-second-quiz-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact foyer/quiz endpoints")
    foyer,quiz=ids.values_at(*KEYS)
    rows=File.readlines("Data/prism-second-quiz-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"O"=>5,"C"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[foyer,9,5,2,8,quiz,14,23,8]
    third=[quiz,8,10,2903,8]
    second=[quiz,22,16,2902,8]
    exit_route=[quiz,14,23,1,2,foyer,9,5,2]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["O",third],["C",second],["F",second],["R",second],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Prism second quiz itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    surf=BlueKalosRoute12Surf
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
    route=BlueKalosRoute13Fly
    power=BlueKalosPowerPlant; gen=BlueKalosPowerGenerator
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"previous badges rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,
      "coumarine_ramos_won"=>true,"r13_north_burn_heal"=>true,
      power::TRAINERS[:bridge][2]=>true,power::PASS=>true,power::TRAINERS[:entrance][2]=>true,
      power::TRAINERS[:corridor][2]=>true)
    gen::WING.each { |key| flags[gen::TRAINERS.fetch(key)[3]]=true }
    admin_key=gen::TRAINERS.fetch(:admin)[3]; aliana_key=gen::TRAINERS.fetch(:aliana)[3]
    flags[admin_key]=true; flags[aliana_key]=true # Only prior hosted receipts, not replayed here.
    check(power.flags.equal?(flags) && gen.flags.equal?(flags) && route.route_open? &&
      !gen.ready? && !power.ready? && gen::WING.all? { |key| gen.won?(flags,key) } &&
      gen.won?(flags,:admin) && gen.won?(flags,:aliana) && !gen.power_online?,"previous gallery and command receipts are wrong")
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower
    check(north.state.equal?(state) && tower.flags.equal?(flags) && !north.ready? && !north.north_open? &&
      !tower.ready? && !tower.entry_open? && !tower.arena_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !north.line(:north) && !north.line(:south),
      "native city readiness leaked before test composition")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_prism.txt"),"scope PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_PRISM_STAR,"Estel",0]
    @expected=[[:RAICHU,35,0,1,:LIGHTNINGROD,%i[THUNDERBOLT SURF FOCUSBLAST NASTYPLOT]]]
    authored=GameData::Trainer.get(*@identity).pokemon
    check(authored.length==1 && authored.first.values_at(:species,:level,:gender)==[:RAICHU,35,1] &&
      !authored.first[:ability] && (authored.first[:moves].nil? || authored.first[:moves].empty?) &&
      GameData::Trainer.try_get(:BLUE_KALOS_PRISM_STAR,"Nelly",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_PRISM_STUDENT,"Finnian",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_PRISM_LEADER,"Clemont",0).nil?,
      "expected only exact authored Estel, with real stock defaults: #{authored.inspect}")
    battle_pay=GameData::TrainerType.get(@identity.first).base_money * authored.first.fetch(:level)
    check(battle_pay==2_100,"original Estel battle payout changed: #{battle_pay.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    check(lead.hasMove?(:PSYSTRIKE) && GameData::Move.get(:PSYSTRIKE).type==:PSYCHIC,"native stock battle input unavailable")
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,
      "native Prism battle not eligible")
    # Restore only the genuine local grid transmission proved in its independent exact run.
    flags[gen::GRID]=gen::TRANSMITTING
    first_key=tower.key(0); second_key=tower.key(1)
    check(!flags.key?(first_key) && !flags.key?(second_key),"quiz record not fresh")
    flags[first_key]=true # Native 46798841802: previous legitimate station win, not rehearsed.
    snapshot=Marshal.dump(flags)
    won=Marshal.dump(flags.merge(second_key=>true))
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"]); money=$player.money; money_stat=$stats.battle_money_gained
    @completed=0; @dialogue=[]; @answers=[]
    check(tower.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    tower.define_singleton_method(:pbMessage) { |text,*args| KalosPrismSecondQuizWindowsProof.record(text,*args) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,
           north::READY_FILE=>north::READY_VALUE,tower::READY_FILE=>tower::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(foyer); $game_player.moveto(9,13)
    scene,old=Scene_Map.new,$scene
    visits=[]
    order_message=_INTL("Bonnie: Comece pela estação anterior.")
    question=_INTL("Qual destes Pokémon evolui para Fletchinder?")
    victory=_INTL("Bonnie: Você acertou e venceu! Pode prosseguir.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      check(!tower.entry_open? && !tower.arena_open?,"readiness required before entrance")
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.entry_open? && !tower.arena_open?,
        "genuine grid allows entry, not arena")
      check(flags[first_key] && !flags.key?(second_key),"inherited first native receipt missed")
      trace("KALOS_NATIVE_PRISM_FIRST_RECEIPT_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], identity: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) && tower.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot, ready: power.ready? && gen.ready? && north.ready? && tower.ready?,
          power: gen.combat_complete? && gen.power_online? && north.north_open? && tower.entry_open?,
          future: !tower.arena_open? && !tower.voltage_open? && fly_disabled?(route) &&
            !defined?(BlueKalosLumioseCabBindings) && !route.ready? && !surf.ready? && !surf.route_open?,
          badge: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          native_payout: $player.money==money+@completed*battle_pay && $stats.battle_money_gained==money_stat+@completed*battle_pay,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          battle_cleanup: $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect} " +
          "cash=#{$player.money-money} battle_cash=#{$stats.battle_money_gained-money_stat} completed=#{@completed}")
        case op
        when "W"; walk(scene,*row)
        when "O"
          check(!$game_map.events.key?(2) && flags[first_key]==true && !flags.key?(second_key),
            "arena mounted or second station precleared")
          native_action(scene,row,"KALOS_PRISM_BONNIE_THREE","quiz(2)")
          check(@answers.empty? && LOADED.empty? && OUTCOMES.empty? && PAYOUT_MESSAGES.empty? &&
            @dialogue==[order_message] && Marshal.dump(flags)==snapshot,"authored preceding-station refusal missing")
          trace("KALOS_NATIVE_PRISM_STATION_THREE_DENIED_BEFORE_STATION_TWO")
        when "C"
          native_action(scene,row,"KALOS_PRISM_BONNIE_TWO","quiz(1)")
          check(@answers==[3] && LOADED.empty? && OUTCOMES.empty? && PAYOUT_MESSAGES.empty? &&
            @dialogue==[order_message,question] && Marshal.dump(flags)==snapshot &&
            $player.money==money && $stats.battle_money_gained==money_stat,
            "original cancel invoked battle, paid or mutated progress")
          trace("KALOS_NATIVE_PRISM_SECOND_QUIZ_CANCEL_NO_BATTLE_OR_PAYOUT")
        when "F"
          check(flags[first_key]==true && !flags.key?(second_key) && @answers==[3] &&
            LOADED.empty? && OUTCOMES.empty?,"second challenge not fresh")
          native_action(scene,row,"KALOS_PRISM_BONNIE_TWO","quiz(1)",135)
          result=OUTCOMES.last
          check(@answers==[3,0] && LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] &&
            result[2]>=1 && result[3..]==[[0],true] && flags[first_key]==true && flags[second_key]==true &&
            Marshal.dump(flags)==won && !tower.arena_open? && @dialogue==[order_message,question,question,victory] &&
            $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1,
            "second native KO, clear or single payout missing: battle=#{result.inspect} answers=#{@answers.inspect} " +
            "cash=#{$player.money-money} battle_cash=#{$stats.battle_money_gained-money_stat} payout_messages=#{PAYOUT_MESSAGES.length}")
          snapshot=won; @completed=1
          trace("KALOS_NATIVE_PRISM_SECOND_CORRECT_ESTEL_RAICHU_KO_2100_ONCE")
        when "R"
          native_action(scene,row,"KALOS_PRISM_BONNIE_TWO","quiz(1)")
          check(@answers==[3,0] && LOADED.length==1 && OUTCOMES.length==1 && @dialogue==[order_message,question,question,victory] &&
            Marshal.dump(flags)==won && !tower.arena_open? && $player.money==money+battle_pay &&
            $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1,
            "completed second station replayed, advanced later station or paid twice")
        when "T"
          if row[5]==quiz
            gate(row,"TORRE_PRISMA_QUIZ",quiz,14,23,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal TORRE_PRISMA_ENTRADA" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
              [[201,0,[0,foyer,9,5,2,0]],[0,0,[]]],"authored foyer return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@completed==1 && tower.entry_open? && !tower.arena_open? && flags[gen::GRID]==gen::TRANSMITTING,
        "second quiz proof incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      tower.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[quiz,foyer] && at==[foyer,9,13] && !north.ready? && !north.north_open? &&
          !tower.ready? && !tower.entry_open? && !tower.arena_open? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==won &&
          $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1 &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          "failed native foyer return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text,*args)
    @dialogue << text
    return nil if args.empty?
    selection= @mode=="C" && @answers.empty? ? 3 : (@mode=="F" && @answers==[3] ? 0 : nil)
    check(!selection.nil? && text==_INTL("Qual destes Pokémon evolui para Fletchinder?") &&
      args==[["Fletchling","Pidgey","Taillow",_INTL("Cancelar")],-1],"unexpected authored second question/options")
    @answers<<selection
    selection
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosPrismTower.entry_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosPrismTower.entry_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored gated foyer port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosPrismTower.#{handler}"]],[0,[]]],"wrong authored Lumiose road sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Prism quiz action action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Prism quiz action interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Prism quiz action action stalled")
    end
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"footstep stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
