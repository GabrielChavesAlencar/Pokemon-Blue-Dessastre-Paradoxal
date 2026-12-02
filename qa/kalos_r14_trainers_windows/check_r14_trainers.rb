# Two original authored optional Route 14 trainers in stock native battles.
module KalosR14TrainersWindowsProof
  MARKER="KALOS_WINDOWS_R14_TRAINERS_NATIVE_OK:AUTHORED_NASH_AND_ANINA_THREE_REAL_KOS_4128_UNIQUE_PAYOUTS_DRY_RETURN"
  COUNTS={"W"=>46,"N"=>1,"R"=>1,"A"=>1,"S"=>1}.freeze
  KEYS=%w[R14].freeze
  def self.check(ok,msg); raise "Kalos R14 Trainers QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "N"=>:nash, "A"=>:anina }.freeze
  ATTACKS={GOOMY: :ICEBEAM, LITWICK: :EARTHPOWER, HAUNTER: :PSYSTRIKE}.freeze
  LOADED=[]; OUTCOMES=[]; PAYOUT_MESSAGES=[]

  def self.mode; @mode; end
  def self.expected; @expected.fetch(@mode); end
  def self.completed; @completed; end
  def self.battle_action?; EXPECTED_KEYS.key?(@mode); end
  def self.identity; @identity.fetch(@mode); end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.gender,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosR14TrainersWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosR14TrainersWindowsProof.trace("R14_TRAINERS_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native R14 trainer battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosR14TrainersWindowsProof.mode
      return super unless stage
      KalosR14TrainersWindowsProof.check(KalosR14TrainersWindowsProof.battle_action? && LOADED.length==KalosR14TrainersWindowsProof.completed,"unexpected or repeated R14 trainer fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosR14TrainersWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosR14TrainersWindowsProof.check(identity==[KalosR14TrainersWindowsProof.identity] && raw==KalosR14TrainersWindowsProof.expected,
        "native loader did not select exact authored R14 trainer party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosR14TrainersWindowsProof.mode
      return scene unless stage
      KalosR14TrainersWindowsProof.check(KalosR14TrainersWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosR14TrainersWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosR14TrainersWindowsProof.party_rows(@foes)==KalosR14TrainersWindowsProof.expected && @foes.length==KalosR14TrainersWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native R14 trainer roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosR14TrainersWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text.start_with?("You got $", "You picked up $")
      answer=super
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native R14 trainer battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosR14TrainersWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living R14 trainer battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosR14TrainersWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosR14TrainersWindowsProof.check(pick && @actions<=24,"invalid or repeated native R14 trainer command")
      chosen=yield(pick)
      KalosR14TrainersWindowsProof.check(chosen,"native R14 trainer scene rejected #{attack} for #{foe.species}")
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosR14TrainersWindowsProof.trace("R14_TRAINERS_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R14_TRAINERS_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/r14-trainers-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==1 && ids.keys==KEYS && ids.values.uniq.length==1,"expected one exact R14 endpoint")
    trail=ids.fetch("R14")
    rows=File.readlines("Data/r14-trainers-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"N"=>5,"R"=>5,"A"=>5,"S"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ints[0]==trail,"out-of-scope map")
      [op,ints]
    end
    nash=[trail,15,17,3102,8]
    anina=[trail,24,13,3103,8]
    check(rows.reject { |op,_| op=="W" }==[["N",nash],["R",nash],["A",anina],["S",anina]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored optional trainer itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb ].each { |f| load File.join(game,"Data",f) }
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
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym) &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RANGER,"Nash",0).nil?,
      "unexpected optional/future story installed")
    flags[gen::GRID]=gen::TRANSMITTING # Prior native console receipt only.
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received",laverre::RIVAL_RECEIPT,laverre::TREVOR_COMPARISON]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh Clemont checkpoint required")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
    flags[win]=true # Authentic native Clemont receipt. No battle, item or payment replay.
    win_nash=laverre::TRAINERS.fetch(:nash)[2]; win_anina=laverre::TRAINERS.fetch(:anina)[2]
    check(!flags.key?(win_nash) && !flags.key?(win_anina),"optional R14 victories must be fresh")
    phases=[flags,flags.merge(win_nash=>true),flags.merge(win_nash=>true,win_anina=>true)].map { |h| Marshal.dump(h) }
    achievements=Marshal.dump(state["achievements"])
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_laverre_trail.txt"),"scoped R14 trainer PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity={"N"=>[:BLUE_KALOS_R14_RANGER,"Nash",0],"A"=>[:BLUE_KALOS_R14_HEX,"Anina",0]}
    @expected={
      "N"=>[[:GOOMY,38,0,0,:GOOEY,%i[DRACOMETEOR ACIDSPRAY FLAMETHROWER SLUDGEBOMB]]],
      "A"=>[[:LITWICK,34,0,1,:DAZZLING,%i[CALMMIND FLAMETHROWER SHADOWBALL ENERGYBALL]],
             [:HAUNTER,34,0,1,:LEVITATE,%i[ENCORE NASTYPLOT SLUDGEBOMB SHADOWBALL]]]
    }
    payouts=@identity.map do |op,profile|
      authored=GameData::Trainer.get(*profile).pokemon
      check(authored.map { |m| [m[:species],m[:level],m[:form] || 0,m[:gender]] }==@expected.fetch(op).map { |p| p[0,4] } &&
        authored.all? { |m| !m[:ability] && (m[:moves].nil? || m[:moves].empty?) },
        "compiled optional R14 trainer roster/defaults changed for #{op}")
      [op,GameData::TrainerType.get(profile.first).base_money*authored.map { |m| m.fetch(:level) }.max]
    end.to_h
    check(payouts=={"N"=>3_040,"A"=>1_088} &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_M,"Calem",0).nil?,"wrong authorized R14 trainer scope or payout")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock lead not natively compatible with #{move}")
      lead.learn_move(move) unless lead.hasMove?(move)
    end
    $player.party.replace([lead])
    check(ATTACKS.values.uniq.all? { |move| lead.hasMove?(move) } && $player.able_pokemon_count==1 &&
      !BattleCreationHelperMethods.skip_battle? && $game_switches[97]!=true,"native optional battle not eligible")
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @completed=0; @mode=nil
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(trail); $game_player.moveto(17,27)
    scene,old=Scene_Map.new,$scene
    phase=0; total=0
    expected_messages=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && laverre.route_open?,
        "prior native Route 14 arrival does not match regional receipts")
      trace("KALOS_NATIVE_LAVERRE_EARLIER_GATE_RECEIPTS_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], shared_state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && laverre.flags.equal?(flags),
          flags: Marshal.dump(flags)==phases[phase], readiness: power.ready? && gen.ready? && north.ready? && tower.ready? &&
            laverre.ready?,
          prior: gen.power_online? && north.north_open? && tower.arena_open? && tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          optional_absent: !flags.key?(laverre::TREVOR_COMPARISON) && !flags.key?(laverre::RIVAL_RECEIPT) &&
            !flags.key?("r14_tm06_received") && !defined?(BlueKalosBallFactory) && !defined?(BlueKalosR14ScaryHouse) &&
            !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          payout: $player.money==money+total && $stats.battle_money_gained==money_stat+total,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "N","A"
          first=op=="N"
          wanted=first ? 1 : 2
          name,callback=first ? ["KALOS_R14_NASH","battle(:nash)"] : ["KALOS_R14_ANINA","battle(:anina)"]
          check(phase==(first ? 0 : 1) && @completed==phase && $game_map.events.keys.sort==[3101,3102,3103,3104],
            "wrong native optional trainer progress or map scope")
          native_action(scene,row,name,callback,105)
          result=OUTCOMES.last; payment=payouts.fetch(op); total+=payment
          expected_messages<<_INTL("You got ${1} for winning!",payment.to_s_formatted)
          check(LOADED.length==phase+1 && OUTCOMES.length==phase+1 && result[0,2]==[1,1] &&
            result[2]>=wanted && result[3..]==[Array.new(wanted,0),true] &&
            Marshal.dump(flags)==phases[phase+1] && $player.money==money+total &&
            $stats.battle_money_gained==money_stat+total && PAYOUT_MESSAGES==expected_messages,
            "real R14 combat, receipt or payout missing for #{op}: #{result.inspect}")
          @completed+=1; phase+=1
          trace("KALOS_NATIVE_R14_#{name}_REAL_KOS=#{wanted} PAYOUT=#{payment}")
        when "R","S"
          first=op=="R"
          name,callback=first ? ["KALOS_R14_NASH","battle(:nash)"] : ["KALOS_R14_ANINA","battle(:anina)"]
          native_action(scene,row,name,callback)
          check(phase==(first ? 1 : 2) && LOADED.length==phase && OUTCOMES.length==phase &&
            Marshal.dump(flags)==phases[phase] && PAYOUT_MESSAGES==expected_messages &&
            $player.money==money+total && $stats.battle_money_gained==money_stat+total,
            "same optional trainer triggered a rematch or duplicate payout")
        end
      end
      check(phase==2 && @completed==2 && total==4_128 && Marshal.dump(flags)==phases[2],
        "native R14 trainer evidence incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      scene.send(:disposeSpritesets); $scene=old
    end
    check(at==[trail,17,27] && !laverre.ready? && !laverre.route_open? &&
          !north.ready? && !north.north_open? && !tower.ready? && !gen.ready? && !power.ready? && tower.voltage_open? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==phases[2] &&
          $player.money==money+4_128 && $stats.battle_money_gained==money_stat+4_128 &&
          $player.badges==badges && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
          Marshal.dump(state["achievements"])==achievements,"failed native optional R14 trainer return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreTrail.#{handler}"]],[0,[]]],"wrong authored optional R14 trainer")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native optional R14 trainer did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"optional R14 trainer moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"optional R14 trainer stalled")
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
end
