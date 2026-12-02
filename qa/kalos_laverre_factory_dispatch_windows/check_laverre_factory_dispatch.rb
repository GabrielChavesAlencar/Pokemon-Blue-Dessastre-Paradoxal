# Real authored Expedição combat and factory panel progress, in an anonymous Windows fixture.
module KalosLaverreFactoryDispatchWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_FACTORY_DISPATCH_NATIVE_OK:THREE_RECEIPTS_COLD_OFFICE_DENIED_REAL_EXPEDICAO_SWALOT_KO_1480_ONCE_4_OF_4_PHYSICAL_OFFICE_RETURN"
  COUNTS={"W"=>110,"T"=>4,"S"=>1,"D"=>1,"B"=>1,"R"=>1,"P"=>1}.freeze
  KEYS=%w[FABRICA_POKEBOLAS_PATIO FABRICA_POKEBOLAS_PRODUCAO FABRICA_POKEBOLAS_COMANDO].freeze
  def self.check(ok,msg); raise "Kalos Laverre Factory Dispatch QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "B"=>:dispatch }.freeze
  ATTACKS={SWALOT: :PSYSTRIKE}.freeze
  LOADED=[]; OUTCOMES=[]; PAYOUT_MESSAGES=[]

  def self.mode; @mode; end
  def self.expected; @expected.fetch(@mode); end
  def self.completed; @completed; end
  def self.battle_action?; EXPECTED_KEYS.key?(@mode); end
  def self.identity; @identity.fetch(@mode); end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosLaverreFactoryDispatchWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native factory dispatch battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosLaverreFactoryDispatchWindowsProof.mode
      return super unless stage
      KalosLaverreFactoryDispatchWindowsProof.check(KalosLaverreFactoryDispatchWindowsProof.battle_action? && LOADED.length==KalosLaverreFactoryDispatchWindowsProof.completed,"unexpected or repeated factory dispatch fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosLaverreFactoryDispatchWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosLaverreFactoryDispatchWindowsProof.check(identity==[KalosLaverreFactoryDispatchWindowsProof.identity] && raw==KalosLaverreFactoryDispatchWindowsProof.expected,
        "native loader did not select exact authored factory dispatch party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosLaverreFactoryDispatchWindowsProof.mode
      return scene unless stage
      KalosLaverreFactoryDispatchWindowsProof.check(KalosLaverreFactoryDispatchWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosLaverreFactoryDispatchWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosLaverreFactoryDispatchWindowsProof.party_rows(@foes)==KalosLaverreFactoryDispatchWindowsProof.expected && @foes.length==KalosLaverreFactoryDispatchWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native factory dispatch roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosLaverreFactoryDispatchWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text.start_with?("You got $", "You picked up $")
      answer=super
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native factory dispatch battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosLaverreFactoryDispatchWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living factory dispatch battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosLaverreFactoryDispatchWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosLaverreFactoryDispatchWindowsProof.check(pick && @actions<=24,"invalid or repeated native factory dispatch command")
      chosen=yield(pick)
      KalosLaverreFactoryDispatchWindowsProof.check(chosen,"native factory dispatch scene rejected #{attack} for #{foe.species}")
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosLaverreFactoryDispatchWindowsProof.trace("LAVERRE_FACTORY_DISPATCH_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_FACTORY_DISPATCH_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-factory-dispatch-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected exact yard/production endpoints")
    yard,floor,office=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-factory-dispatch-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"S"=>5,"B"=>5,"R"=>5,"P"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[yard,14,10,1,8,floor,15,19,8]
    sign=[floor,13,18,3405,8]
    dispatch=[floor,22,8,3404,8]
    office_entry=[floor,15,1,1,8,office,12,13,8]
    office_exit=[office,12,13,1,2,floor,15,1,2]
    exit_route=[floor,15,19,2,2,yard,14,10,2]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["S",sign],["D",office_entry],["B",dispatch],
      ["R",dispatch],["P",sign],["T",office_entry],["T",office_exit],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored office/dispatch itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb KalosLaverreGym.rb KalosBallFactory.rb].each { |f| load File.join(game,"Data",f) }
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
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower; laverre=BlueKalosLaverreTrail
    services=BlueKalosLaverreServices; gym=BlueKalosLaverreGym; factory=BlueKalosBallFactory
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      services.flags.equal?(flags) && gym.flags.equal?(flags) && factory.flags.equal?(flags) &&
      !north.ready? && !gym.ready? && !services.ready? && !factory.ready? && !factory.factory_open? &&
      !defined?(BlueKalosLumioseCabBindings) && GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_GRUNT_M,"Doca",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_SCIENTIST,"Celosia",0).nil?,
      "unexpected story, services or factory combat readiness before disposable QA")
    flags[gen::GRID]=gen::TRANSMITTING
    quizzes=(0...4).map { |i| tower.key(i) }
    clemont="prism_clemont_won"; valerie="laverre_valerie_won"
    wing=gym::TRAINERS.values.map(&:last)+gym::SEALS.values.map(&:first)
    check((quizzes+wing+[clemont,valerie,"laverre_tm99_received"]).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },
      "unexpected revived factory checkpoint")
    quizzes.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE") && BlueRegions.award(state,"KALOS","FAIRY"),
      "verified prior local badges cannot be restored")
    flags[clemont]=true; flags[valerie]=true
    wing.each { |key| flags[key]=true } # Prior legitimate battles and seals; not replayed here.
    verified=%i[dock assembly packing]
    dispatch_key=factory::PREFIX+"dispatch_won"
    check(flags.keys.none? { |k| k.start_with?(factory::PREFIX) },"factory battle state was not fresh")
    # Prior genuine receipts 46833821153 and 46835375359; not fights, payouts or replay in this run.
    verified.each { |key| flags[factory::PREFIX+key.to_s+"_won"]=true }
    phases=[flags,flags.merge(dispatch_key=>true)].map { |v| Marshal.dump(v) }
    achievements=Marshal.dump(state["achievements"])
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_ball_factory.txt"),"scoped dispatch PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    kind=:BLUE_KALOS_FACTORY_GRUNT_F
    @identity={"B"=>[kind,"Expedicao",0]}
    @expected={"B"=>[[:SWALOT,37,0,:GLUTTONY,%i[SLUDGEBOMB GIGADRAIN ICEBEAM EARTHQUAKE]]]}
    authored=GameData::Trainer.get(*@identity.fetch("B")).pokemon
    check(authored.map { |m| [m[:species],m[:level],m[:form] || 0] }==[[:SWALOT,37,0]] &&
      authored.all? { |m| !m[:ability] && (m[:moves].nil? || m[:moves].empty?) } &&
      GameData::TrainerType.get(kind).base_money==40 &&
      factory::TRAINERS.reject { |key,_| key==:dispatch }.none? { |_,id| GameData::Trainer.try_get(*id,0) },
      "compiled original dispatch party, expected defaults, payout or scope changed")
    lead=Pokemon.new(:MEWTWO,100)
    check(lead.compatible_with_move?(:PSYSTRIKE),"stock lead not natively compatible with Psystrike")
    lead.learn_move(:PSYSTRIKE) unless lead.hasMove?(:PSYSTRIKE)
    $player.party.replace([lead])
    check(lead.hasMove?(:PSYSTRIKE) && $player.able_pokemon_count==1 && $game_switches[97]!=true &&
          !BattleCreationHelperMethods.skip_battle?,"native dispatch battle not eligible")
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]; @completed=0
    check(factory.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    factory.define_singleton_method(:pbMessage) { |text,*| KalosLaverreFactoryDispatchWindowsProof.record(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
      tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE,
      factory::READY_FILE=>factory::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(yard); $game_player.moveto(14,18)
    scene,old=Scene_Map.new,$scene
    visits=[]; phase=0; total=0
    panel=lambda { |n| _INTL("O escritório continua tomado. Recrutas vencidos na produção: {1}/{2}.",n,4) }
    open_panel=_INTL("A produção está livre dos recrutas. O último bloqueio está no escritório da presidência.")
    repeat=_INTL("Este posto da Equipe Flare foi neutralizado.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.fairy_open? &&
        factory.ready? && factory.factory_open? && !factory.office_open?,
        "prior verified production receipt did not restore only the floor")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            gym.flags.equal?(flags) && factory.flags.equal?(flags),
          flags: Marshal.dump(flags)==phases.fetch(phase) && !flags.key?("laverre_tm99_received"),
          prior: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? && gym.ready? && !services.ready? &&
            gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.fairy_open?,
          gates: factory.ready? && factory.factory_open? &&
            factory.office_open? == (phase==1) && !factory.combat_complete? && !factory.factory_safe?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          payout: $player.money==money+total && $stats.battle_money_gained==money_stat+total,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "S","P"
          check($game_map.events.keys.sort==[1,2,3401,3402,3403,3404,3405] && visits==[floor] &&
            phase==(op=="S" ? 0 : 1),"wrong original dispatch floor checkpoint")
          native_action(scene,row,"KALOS_FACTORY_PAINEL_PRODUCAO","floor_status")
          wanted=phase==0 ? [panel.call(3)] : [panel.call(3),panel.call(3),repeat,open_panel]
          check(@dialogue==wanted && Marshal.dump(flags)==phases[phase] && factory.office_open? == (phase==1),
            "native panel failed before or after fourth win: #{@dialogue.inspect}")
          trace("KALOS_NATIVE_FACTORY_DISPATCH_PANEL_PHASE=#{phase+3}_OF_4")
        when "D"
          gate(row,"FABRICA_POKEBOLAS_COMANDO",office,12,13,8,"office")
          check(phase==0 && !factory.office_open?,"three genuine receipts must not permit entry")
          blocked_port(scene,row,panel.call(3))
          check(at==[floor,15,1] && @dialogue==[panel.call(3),panel.call(3)] &&
            Marshal.dump(flags)==phases[0] && LOADED.empty? && OUTCOMES.empty?,
            "authored 3/4 touchdown failed to deny and leave state unchanged")
          trace("KALOS_NATIVE_FACTORY_DISPATCH_COLD_OFFICE_DENIED_WITH_3_RECEIPTS")
        when "B"
          check(phase==0 && @completed==0,"dispatch cannot start twice")
          native_action(scene,row,"KALOS_FACTORY_FLARE_EXPEDICAO","battle(:dispatch)",105)
          result=OUTCOMES.last; total=1_480
          check(LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] && result[2]>=1 &&
            result[3..]==[[0],true] && Marshal.dump(flags)==phases[1] && factory.office_open? &&
            !factory.combat_complete? && !factory.factory_safe? &&
            $player.money==money+total && $stats.battle_money_gained==money_stat+total &&
            PAYOUT_MESSAGES==[_INTL("You got ${1} for winning!",total.to_s_formatted)] &&
            @dialogue==[panel.call(3),panel.call(3)],
            "real dispatch KO, sole receipt or payout mismatch: #{result.inspect}")
          @completed=1; phase=1
          trace("KALOS_NATIVE_FACTORY_DISPATCH_REAL_KO_SWALOT_37_PAYOUT_1480")
        when "R"
          native_action(scene,row,"KALOS_FACTORY_FLARE_EXPEDICAO","battle(:dispatch)")
          check(phase==1 && @dialogue==[panel.call(3),panel.call(3),repeat] && LOADED.length==1 &&
            OUTCOMES.length==1 && Marshal.dump(flags)==phases[1] && $player.money==money+total,
            "dispatch rematch, missing repeat or duplicate payout")
        when "T"
          if row==entry
            gate(row,"FABRICA_POKEBOLAS_PRODUCAO",floor,15,19,8)
          elsif row==office_entry
            gate(row,"FABRICA_POKEBOLAS_COMANDO",office,12,13,8,"office")
            check(phase==1 && factory.office_open? && !factory.combat_complete?,
              "real office access is exclusive to all four production wins")
          elsif row==office_exit
            verify_direct(row,"FABRICA_POKEBOLAS_PRODUCAO",floor,15,1,2)
          else
            check(row==exit_route,"unexpected transfer")
            verify_direct(row,"FABRICA_POKEBOLAS_PATIO",yard,14,10,2)
          end
          transfer(scene,row); visits<<$game_map.map_id
          if row==office_entry
            check($game_map.events.keys.sort==[1,3401,3402,3403,3404] && at==[office,12,13] &&
              phase==1 && @completed==1 && Marshal.dump(flags)==phases[1] &&
              !factory.combat_complete? && !factory.factory_safe?,
              "wrong original office, or changed office battle/restoration state")
            trace("KALOS_NATIVE_FACTORY_DISPATCH_4_OF_4_PHYSICAL_OFFICE_ARRIVAL_NO_COMBAT")
          end
        end
      end
      check(phase==1 && @completed==1 && total==1_480 && factory.factory_open? &&
        factory.office_open? && !factory.factory_safe? && Marshal.dump(flags)==phases[1],"native dispatch roundtrip incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      factory.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[floor,office,floor,yard] && at==[yard,14,18] && !factory.ready? && !factory.factory_open? &&
          !factory.office_open? && !factory.factory_safe? && gym.fairy_open? && !gym.ready? && !laverre.ready? &&
          !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==phases[1] &&
          $player.money==money+1_480 && $stats.battle_money_gained==money_stat+1_480 && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native factory dispatch, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue << text
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored office/factory direct return changed")
  end

  def self.blocked_port(scene,row,expected)
    map,x,y,_,d=row
    e=event(row,1)
    count=@dialogue.length
    dx,dy=DIR.fetch(d)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+8
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"native cold portal never activated")
    loop do
      frame(scene)
      check([ [map,x,y], [map,x+dx,y+dy] ].include?(at),"office portal transferred or displaced player")
      break unless e.starting || $game_player.moving? || $game_player.jumping? || $game_system.map_interpreter.running?
      check(System.uptime<due,"cold portal interpreter stalled")
    end
    check(@dialogue[count..]==[expected] && !$game_temp.player_transferring,
      "cold portal did not run authored office denial and finish without transfer")
    walk(scene,map,x+dx,y+dy,10-d) if at==[map,x+dx,y+dy]
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing,scope="factory")
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosBallFactory.#{scope}_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosBallFactory.#{scope}_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Factory floor port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosBallFactory.#{handler}"]],[0,[]]],"wrong authored Factory dispatch interaction")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Factory floor panel did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Factory floor panel moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Factory floor panel stalled")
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
