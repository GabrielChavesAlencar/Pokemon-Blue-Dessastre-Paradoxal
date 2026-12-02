# The original Clemont arena battle and its own regional reward.
module KalosPrismClemontWindowsProof
  MARKER="KALOS_WINDOWS_PRISM_CLEMONT_NATIVE_OK:THREE_NATIVE_KOS_VOLTAGE_TM24_5920_ONCE_REENTRY_RETURN"
  COUNTS={"W"=>98,"T"=>4,"F"=>1,"R"=>1}.freeze
  KEYS=%w[TORRE_PRISMA_QUIZ TORRE_PRISMA_ARENA].freeze
  def self.check(ok,msg); raise "Kalos Prism Clemont QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "F"=>:clemont }.freeze
  ATTACKS={EMOLGA: :PSYSTRIKE, MAGNETON: :PSYSTRIKE, HELIOLISK: :PSYSTRIKE}.freeze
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
      return super unless KalosPrismClemontWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosPrismClemontWindowsProof.trace("PRISM_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Prism arena battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosPrismClemontWindowsProof.mode
      return super unless stage
      KalosPrismClemontWindowsProof.check(KalosPrismClemontWindowsProof.battle_action? && LOADED.length==KalosPrismClemontWindowsProof.completed,"unexpected or repeated Prism arena fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosPrismClemontWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosPrismClemontWindowsProof.trace("PRISM_CLEMONT_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosPrismClemontWindowsProof.check(identity==[KalosPrismClemontWindowsProof.identity] && raw==KalosPrismClemontWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosPrismClemontWindowsProof.mode
      return scene unless stage
      KalosPrismClemontWindowsProof.check(KalosPrismClemontWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosPrismClemontWindowsProof.trace("PRISM_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosPrismClemontWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosPrismClemontWindowsProof.party_rows(@foes)==KalosPrismClemontWindowsProof.expected && @foes.length==KalosPrismClemontWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosPrismClemontWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosPrismClemontWindowsProof.trace("PRISM_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosPrismClemontWindowsProof.trace("PRISM_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosPrismClemontWindowsProof.trace("PRISM_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosPrismClemontWindowsProof.trace("PRISM_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text==_INTL("You got ${1} for winning!",5_920.to_s_formatted)
      answer=super
      KalosPrismClemontWindowsProof.trace("PRISM_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Prism arena battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosPrismClemontWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosPrismClemontWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosPrismClemontWindowsProof.trace("PRISM_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosPrismClemontWindowsProof.check(pick && @actions<=24,"invalid or repeated native Prism arena command")
      chosen=yield(pick)
      KalosPrismClemontWindowsProof.check(chosen,"native Prism scene rejected #{attack} for #{foe.species}")
      KalosPrismClemontWindowsProof.trace("PRISM_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosPrismClemontWindowsProof.trace("PRISM_CLEMONT_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_PRISM_CLEMONT_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/prism-clemont-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact quiz/arena endpoints")
    quiz,arena=ids.values_at(*KEYS)
    rows=File.readlines("Data/prism-clemont-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[quiz,15,3,2,8,arena,10,15,8]
    leader=[arena,10,5,2901,8]
    exit_route=[arena,10,15,1,2,quiz,15,3,2]
    check(rows.reject { |op,_| op=="W" }==
      [["T",entry],["F",leader],["T",exit_route],["T",entry],["R",leader],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Clemont itinerary")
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
    @identity=[:BLUE_KALOS_PRISM_LEADER,"Clemont",0]
    @expected=[[:EMOLGA,35,0,0,:STATIC,%i[VOLTSWITCH QUICKATTACK AERIALACE]],
      [:MAGNETON,35,0,2,:STURDY,%i[THUNDERBOLT ELECTRICTERRAIN MIRRORSHOT]],
      [:HELIOLISK,37,0,0,:DRYSKIN,%i[THUNDERBOLT QUICKATTACK GRASSKNOT]]]
    authored=GameData::Trainer.get(*@identity).pokemon
    compiled=authored.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]] }
    compiled_expected=@expected.map(&:dup)
    compiled_expected[1][3]=nil # No authored gender field for the stock genderless Magneton.
    check(compiled==compiled_expected && GameData::Trainer.try_get(:BLUE_KALOS_PRISM_FAN,"Lydie",0).nil? &&
      GameData::Species.get(:MAGNETON).gender_ratio==:Genderless,
      "expected only exact authored Clemont party: #{compiled.inspect}")
    battle_pay=GameData::TrainerType.get(@identity.first).base_money * authored.map { |mon| mon.fetch(:level) }.max
    check(battle_pay==5_920,"original Clemont battle payout changed: #{battle_pay.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    check(lead.hasMove?(:PSYSTRIKE) && GameData::Move.get(:PSYSTRIKE).type==:PSYCHIC,"native stock battle input unavailable")
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,
      "native Prism battle not eligible")
    # Restored receipts were proven in the independent same-branch native QA runs, not replayed here.
    flags[gen::GRID]=gen::TRANSMITTING
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"; claimed="prism_tm24_received"
    check((keys+[win,claimed]).none? { |key| flags.key?(key) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"quiz or leader record not fresh")
    keys.each { |key| flags[key]=true }
    tm=GameData::Item.get(:TM24)
    check(tm.move==:THUNDERBOLT && tm.is_machine? && tm.is_TR? && tm.field_use==5 &&
      tm.pocket==9 && tm.consumable==true && $bag.quantity(:TM24)==0,
      "exact stock Thunderbolt reward unavailable or preloaded")
    flags_before=Marshal.dump(flags); flags_after=Marshal.dump(flags.merge(win=>true,claimed=>true))
    bag_before=Marshal.dump($bag)
    preview=Marshal.load(bag_before)
    check(preview.add(:TM24,1) && preview.quantity(:TM24)==1,"test bag cannot receive one stock TM24")
    bag_after=Marshal.dump(preview)
    achievements_before=Marshal.dump(state["achievements"])
    preview=Marshal.load(achievements_before)
    check(preview.fetch("KALOS")==%w[BUG CLIFF RUMBLE PLANT],"earlier regional badges unacceptable")
    preview["KALOS"]<<"VOLTAGE"
    achievements_after=Marshal.dump(preview)
    badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @completed=0; @dialogue=[]; @receipt=[]; @grants=[]; @receiving=false
    receiver=tower.method(:pbReceiveItem)
    check(receiver.owner==Object && tower.method(:pbMessage).owner==Object,"stock receipt/dialogue receiver unavailable")
    tower.define_singleton_method(:pbMessage) { |text,*| KalosPrismClemontWindowsProof.record(text) }
    tower.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      KalosPrismClemontWindowsProof.reward(receiver,item,quantity)
    end
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,
           north::READY_FILE=>north::READY_VALUE,tower::READY_FILE=>tower::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(quiz); $game_player.moveto(14,23)
    scene,old=Scene_Map.new,$scene
    visits=[]
    speeches=[_INTL("Clemont: Vamos colocar sua estratégia à prova!"),
              _INTL("Clemont: Você conquistou a Insígnia Voltage!")]
    begin
      $scene=scene; scene.send(:createSpritesets)
      check(!tower.entry_open? && !tower.arena_open? && !tower.voltage_open?,"readiness leaked before detached markers")
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.entry_open? && tower.arena_open? &&
        !tower.voltage_open? && keys.all? { |key| flags[key]==true },"previous true receipts should open only arena access")
      trace("KALOS_NATIVE_PRISM_FOUR_QUIZZES_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        victorious=@completed==1
        invariants={
          map: at==row[0,3], identity: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) && tower.flags.equal?(flags),
          flags: Marshal.dump(flags)==(victorious ? flags_after : flags_before),
          ready: power.ready? && gen.ready? && north.ready? && tower.ready?,
          power: gen.combat_complete? && gen.power_online? && north.north_open? && tower.entry_open? && tower.arena_open?,
          regional_award: tower.voltage_open? == victorious &&
            Marshal.dump(state["achievements"])==(victorious ? achievements_after : achievements_before),
          stock_award: $player.badges==badges && Marshal.dump($bag)==(victorious ? bag_after : bag_before),
          scope: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          native_payout: $player.money==money+@completed*battle_pay && $stats.battle_money_gained==money_stat+@completed*battle_pay,
          party: $player.party==[lead],
          battle_cleanup: $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect} " +
          "cash=#{$player.money-money} battle_cash=#{$stats.battle_money_gained-money_stat} completed=#{@completed}")
        case op
        when "W"; walk(scene,*row)
        when "F"
          check(visits==[arena] && !tower.voltage_open? && LOADED.empty? && OUTCOMES.empty? && @grants.empty? &&
            @dialogue.empty? && @receipt.empty?,"leader not fresh at first native entry")
          native_action(scene,row,"KALOS_LEADER_CLEMONT","clemont",155)
          result=OUTCOMES.last
          trace("KALOS_NATIVE_PRISM_CLEMONT_AFTER_NATIVE #{[result,flags[win],flags[claimed],$bag.quantity(:TM24),@grants,@dialogue,@receipt].inspect.dump}")
          check(LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] &&
            result[2]>=3 && result[3..]==[[0,0,0],true] && tower.voltage_open? &&
            Marshal.dump(flags)==flags_after && Marshal.dump(state["achievements"])==achievements_after &&
            $player.badges==badges && $player.money==money+battle_pay &&
            $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1,
            "real three-KO result, regional Voltage or sole native payout missing: #{result.inspect}")
          check(@grants==[[:TM24,1,1,true]] && $bag.quantity(:TM24)==1 && Marshal.dump($bag)==bag_after &&
            @dialogue==speeches && @receipt.length==2 && @receipt[0].start_with?("\\me[Machine get]") &&
            @receipt[0].include?(GameData::Move.get(:THUNDERBOLT).name) &&
            @receipt[1].include?("<icon=bagPocket#{tm.pocket}>"),"single original Thunderbolt receipt or dialogue missing")
          @completed=1
          trace("KALOS_NATIVE_PRISM_CLEMONT_THREE_KOS_VOLTAGE_TM24_5920_ONCE")
        when "R"
          check(visits==[arena,quiz,arena],"second interaction did not occur after physical re-entry")
          native_action(scene,row,"KALOS_LEADER_CLEMONT","clemont")
          check(LOADED.length==1 && OUTCOMES.length==1 && @grants==[[:TM24,1,1,true]] &&
            @dialogue==speeches && @receipt.length==2 && $bag.quantity(:TM24)==1 &&
            $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay &&
            PAYOUT_MESSAGES.length==1,"physical re-entry repeated original fight or reward")
          trace("KALOS_NATIVE_PRISM_CLEMONT_REENTERED_NO_REPLAY_OR_DUPLICATE")
        when "T"
          if row[5]==arena
            gate(row,"TORRE_PRISMA_ARENA",arena,10,15,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal TORRE_PRISMA_QUIZ" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
              [[201,0,[0,quiz,15,3,2,0]],[0,0,[]]],"authored quiz return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@completed==1 && tower.arena_open? && tower.voltage_open? && flags[gen::GRID]==gen::TRANSMITTING,
        "Clemont proof incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      tower.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[arena,quiz,arena,quiz] && at==[quiz,14,23] && !north.ready? && !north.north_open? &&
          !tower.ready? && !tower.entry_open? && !tower.arena_open? && !gen.ready? && !power.ready? &&
          tower.voltage_open? && fly_disabled?(route) && Marshal.dump($bag)==bag_after && Marshal.dump(flags)==flags_after &&
          $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1 &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements_after,
          "failed native Clemont reward, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.reward(receiver,item,quantity)
    check(@mode=="F" && item==:TM24 && quantity==1 && @grants.empty? &&
      $bag.quantity(:TM24)==0 && OUTCOMES.last&.first==1 && BlueKalosPrismTower.voltage_open?,
      "early, wrong, or repeated stock Thunderbolt delivery")
    check(!@receiving && @receipt.empty?,"duplicate stock receipt")
    @receiving=true
    begin
      result=receiver.call(item,quantity)
    ensure
      @receiving=false
    end
    @grants<<[item,quantity,$bag.quantity(:TM24),result]
    result
  end

  def self.record(text)
    (@receiving ? @receipt : @dialogue)<<text
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosPrismTower.arena_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosPrismTower.arena_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored gated arena port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosPrismTower.#{handler}"]],[0,[]]],"wrong authored Lumiose road sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Prism arena action action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Prism arena action interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Prism arena action action stalled")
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
