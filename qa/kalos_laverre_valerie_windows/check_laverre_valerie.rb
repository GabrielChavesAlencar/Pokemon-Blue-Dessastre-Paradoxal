# Original Valerie battle and fail-closed incompatible TM99 in the Windows stock engine.
module KalosLaverreValerieWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_VALERIE_NATIVE_OK:THREE_NATIVE_KOS_FAIRY_6720_ONCE_WRONG_TM99_REFUSED_REENTRY_RETURN"
  COUNTS={"W"=>76,"T"=>4,"F"=>1,"R"=>1}.freeze
  KEYS=%w[LAVERRE_ALA_LESTE LAVERRE_VALERIE].freeze
  def self.check(ok,msg); raise "Kalos Laverre Valerie QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "F"=>:valerie }.freeze
  ATTACKS={MAWILE: :EARTHPOWER, MRMIME: :ICEBEAM, SYLVEON: :PSYSTRIKE}.freeze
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
      return super unless KalosLaverreValerieWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Laverre arena battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosLaverreValerieWindowsProof.mode
      return super unless stage
      KalosLaverreValerieWindowsProof.check(KalosLaverreValerieWindowsProof.battle_action? && LOADED.length==KalosLaverreValerieWindowsProof.completed,"unexpected or repeated Laverre arena fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosLaverreValerieWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosLaverreValerieWindowsProof.check(identity==[KalosLaverreValerieWindowsProof.identity] && raw==KalosLaverreValerieWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosLaverreValerieWindowsProof.mode
      return scene unless stage
      KalosLaverreValerieWindowsProof.check(KalosLaverreValerieWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosLaverreValerieWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosLaverreValerieWindowsProof.party_rows(@foes)==KalosLaverreValerieWindowsProof.expected && @foes.length==KalosLaverreValerieWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosLaverreValerieWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text==_INTL("You got ${1} for winning!",6_720.to_s_formatted)
      answer=super
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Laverre arena battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosLaverreValerieWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosLaverreValerieWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosLaverreValerieWindowsProof.check(pick && @actions<=24,"invalid or repeated native Laverre arena command")
      chosen=yield(pick)
      KalosLaverreValerieWindowsProof.check(chosen,"native Laverre scene rejected #{attack} for #{foe.species}")
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosLaverreValerieWindowsProof.trace("LAVERRE_VALERIE_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_VALERIE_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-valerie-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact east wing/arena endpoints")
    east,arena=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-valerie-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[east,10,3,3,8,arena,10,14,8]
    leader=[arena,10,5,3301,8]
    exit_route=[arena,10,14,1,2,east,10,3,2]
    check(rows.reject { |op,_| op=="W" }==
      [["T",entry],["F",leader],["T",exit_route],["T",entry],["R",leader],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Valerie itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb KalosLaverreGym.rb].each { |f| load File.join(game,"Data",f) }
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
    services=BlueKalosLaverreServices; gym=BlueKalosLaverreGym
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      services.flags.equal?(flags) && gym.flags.equal?(flags) && !north.ready? && !tower.ready? &&
      !laverre.ready? && !services.ready? && !gym.ready? && !defined?(BlueKalosBallFactory),
      "unexpected readiness before detached setup")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_laverre_gym.txt"),"scoped Valerie PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_VALERIE_LEADER,"Valerie",0]
    @expected=[[:MAWILE,38,0,1,:HYPERCUTTER,%i[FEINTATTACK CRUNCH IRONDEFENSE]],
      [:MRMIME,39,0,1,:SOUNDPROOF,%i[LIGHTSCREEN REFLECT PSYCHIC DAZZLINGGLEAM]],
      [:SYLVEON,42,0,0,:CUTECHARM,%i[DAZZLINGGLEAM QUICKATTACK SWIFT CHARM]]]
    authored=GameData::Trainer.get(*@identity).pokemon
    compiled=authored.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]] }
    check(compiled==@expected && GameData::Trainer.try_get(:BLUE_KALOS_LAVERRE_FURISODE,"Linnea",0).nil?,
      "expected only exact original Valerie party: #{compiled.inspect}")
    battle_pay=GameData::TrainerType.get(@identity.first).base_money * authored.map { |m| m.fetch(:level) }.max
    check(battle_pay==6_720,"original Valerie battle payout changed #{battle_pay.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock lead incompatible with #{move}")
      lead.learn_move(move) unless lead.hasMove?(move)
    end
    check(ATTACKS.values.all? { |move| lead.hasMove?(move) },"stock lead lost a test input move")
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,
      "native Valerie battle not eligible")
    flags[gen::GRID]=gen::TRANSMITTING
    quizzes=(0...4).map { |i| tower.key(i) }
    clemont_win="prism_clemont_won"; victory="laverre_valerie_won"; receipt="laverre_tm99_received"
    gym_wins=gym::TRAINERS.values.map(&:last)
    seals=gym::SEALS.values.map(&:first)
    check((quizzes+[clemont_win,victory,receipt]+gym_wins+seals).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },
      "Valerie or wing flags not fresh")
    quizzes.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified prior Voltage cannot be restored")
    flags[clemont_win]=true
    # Genuine four wing wins and both panel receipts already verified in separate native jobs.
    (gym_wins+seals).each { |k| flags[k]=true }
    wrong_tm=GameData::Item.get(:TM99)
    check(wrong_tm.id==:TM99 && wrong_tm.move==:WATERFALL && wrong_tm.is_machine? && wrong_tm.is_TR? &&
      wrong_tm.field_use==5 && wrong_tm.pocket==9 && $bag.quantity(:TM99)==0,
      "pinned stock TM99 is not the expected incompatible Waterfall record")
    original_item=Marshal.dump(wrong_tm)
    flags_before=Marshal.dump(flags); flags_after=Marshal.dump(flags.merge(victory=>true))
    bag=Marshal.dump($bag); badges=$player.badges.dup
    ach_before=Marshal.dump(state["achievements"])
    preview=Marshal.load(ach_before)
    check(preview.fetch("KALOS")==%w[BUG CLIFF RUMBLE PLANT VOLTAGE],"earlier regional badges unexpected")
    preview["KALOS"]<<"FAIRY"
    ach_after=Marshal.dump(preview)
    money=$player.money; money_stat=$stats.battle_money_gained
    @completed=0; @dialogue=[]; @attempts=[]
    original_reward=gym.method(:dazzling_gleam)
    check(original_reward.owner==gym.singleton_class && gym.method(:pbMessage).owner==Object &&
      gym.method(:pbReceiveItem).owner==Object,"original stock reward callbacks unavailable")
    gym.define_singleton_method(:pbMessage) { |msg,*| KalosLaverreValerieWindowsProof.record(msg) }
    gym.define_singleton_method(:dazzling_gleam) do |local|
      KalosLaverreValerieWindowsProof.observe(original_reward,local)
    end
    gym.define_singleton_method(:pbReceiveItem) { |*| raise "Wrong/disallowed item delivery was attempted" }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(east); $game_player.moveto(14,15)
    scene,old=Scene_Map.new,$scene
    visits=[]
    speeches=[_INTL("Valerie: Os selos reconheceram você. Agora vamos batalhar."),
              _INTL("Valerie: Você conquistou a Insígnia Fada!")]
    begin
      $scene=scene; scene.send(:createSpritesets)
      check(!gym.gym_open? && !gym.arena_open? && !gym.fairy_open?,"readiness leaked before detached markers")
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.arena_open? &&
        !gym.fairy_open? && (gym_wins+seals).all? { |key| flags[key]==true },"prior receipts must allow only arena access")
      trace("KALOS_NATIVE_LAVERRE_VALERIE_TWO_SEALS_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        victorious=@completed==1
        invariants={
          map: at==row[0,3], identity: state.equal?($PokemonGlobal.blue_regions) &&
            north.state.equal?(state) && services.flags.equal?(flags) && gym.flags.equal?(flags),
          flags: Marshal.dump(flags)==(victorious ? flags_after : flags_before) && !flags.key?(receipt),
          ready: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? && gym.ready? && !services.ready?,
          prior: gen.power_online? && north.north_open? && tower.voltage_open? && gym.gym_open? && gym.arena_open?,
          regional_award: gym.fairy_open? == victorious &&
            Marshal.dump(state["achievements"])==(victorious ? ach_after : ach_before),
          item_refusal: $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump(GameData::Item.get(:TM99))==original_item,
          scope: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosBallFactory) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          native_payout: $player.money==money+@completed*battle_pay && $stats.battle_money_gained==money_stat+@completed*battle_pay,
          party: $player.party==[lead],
          battle_cleanup: $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "F"
          check(visits==[arena] && !gym.fairy_open? && LOADED.empty? && OUTCOMES.empty? && @attempts.empty? &&
            @dialogue.empty?,"leader not fresh at first native entry")
          native_action(scene,row,"KALOS_FAIRY_VALERIE","valerie",155)
          result=OUTCOMES.last
          trace("KALOS_NATIVE_LAVERRE_VALERIE_NATIVE_RESULT #{[result,flags[victory],flags[receipt],@attempts,@dialogue].inspect.dump}")
          check(LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] && result[2]>=3 &&
            result[3..]==[[0,0,0],true] && gym.fairy_open? && @dialogue==speeches &&
            Marshal.dump(flags)==flags_after && Marshal.dump(state["achievements"])==ach_after &&
            $player.badges==badges && $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay &&
            PAYOUT_MESSAGES.length==1 && Marshal.dump($bag)==bag && @attempts==[["F",:WATERFALL,false]],
            "real three KOs, regional Fairy, native payout or stock reward refusal missing")
          @completed=1
          trace("KALOS_NATIVE_LAVERRE_VALERIE_THREE_KOS_FAIRY_6720_WRONG_TM99_REFUSED")
        when "R"
          check(visits==[arena,east,arena],"second talk did not follow physical re-entry")
          native_action(scene,row,"KALOS_FAIRY_VALERIE","valerie")
          check(LOADED.length==1 && OUTCOMES.length==1 && @attempts==[["F",:WATERFALL,false],["R",:WATERFALL,false]] &&
            @dialogue==speeches && Marshal.dump($bag)==bag && !flags.key?(receipt) &&
            $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay &&
            PAYOUT_MESSAGES.length==1,"physical re-entry repeated battle, payout or wrongly delivered a TM")
          trace("KALOS_NATIVE_LAVERRE_VALERIE_PHYSICAL_REENTRY_NO_REMATCH_TM99_STILL_REFUSED")
        when "T"
          if row[5]==arena
            gate(row,"LAVERRE_VALERIE",arena,10,14,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal LAVERRE_ALA_LESTE" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
              [[201,0,[0,east,10,3,2,0]],[0,0,[]]],"authored east return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@completed==1 && gym.arena_open? && gym.fairy_open? && flags[gen::GRID]==gen::TRANSMITTING,
        "Valerie native proof incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gym.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      gym.define_singleton_method(:dazzling_gleam,original_reward)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[arena,east,arena,east] && at==[east,14,15] && !gym.ready? && !gym.gym_open? && !gym.arena_open? &&
          gym.fairy_open? && !laverre.ready? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==flags_after &&
          $player.money==money+battle_pay && $stats.battle_money_gained==money_stat+battle_pay && PAYOUT_MESSAGES.length==1 &&
          $player.badges==badges && Marshal.dump(state["achievements"])==ach_after,
          "failed native Valerie award, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.observe(original_reward,local)
    check(%w[F R].include?(@mode) && OUTCOMES.last&.first==1 && BlueKalosLaverreGym.fairy_open? &&
      local.equal?(BlueKalosLaverreGym.flags) && !local.key?("laverre_tm99_received"),
      "original TM callback started before genuine win or on wrong state")
    move=GameData::Item.get(:TM99).move
    result=original_reward.call(local)
    @attempts<<[@mode,move,result]
    check(move==:WATERFALL && result==false && !local.key?("laverre_tm99_received"),
      "original stock TM99 mismatch did not fail closed")
    result
  end

  def self.record(msg)
    @dialogue<<msg
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosLaverreGym.arena_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosLaverreGym.arena_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Laverre arena port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreGym.#{handler}"]],[0,[]]],"wrong author leader event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Valerie event did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Valerie event moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native Valerie interaction stalled")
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
