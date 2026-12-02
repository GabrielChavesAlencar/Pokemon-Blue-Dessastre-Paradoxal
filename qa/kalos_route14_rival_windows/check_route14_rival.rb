# Optional original post-Clemont Route 14 Serena rival battle.
module KalosRoute14RivalWindowsProof
  MARKER="KALOS_WINDOWS_ROUTE14_RIVAL_NATIVE_OK:CHESPIN_SERENA_V0_DECLINE_THREE_NATIVE_KOS_NO_PAYOUT_NO_REPLAY_RETURN"
  COUNTS={"W"=>52,"T"=>2,"D"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[LUMIOSE_NORTE R14].freeze
  def self.check(ok,msg); raise "Kalos Route 14 Rival QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "F"=>:serena }.freeze
  ATTACKS={MEOWSTIC: :CRUNCH, ABSOL: :AURASPHERE, DELPHOX: :EARTHPOWER}.freeze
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
      return super unless KalosRoute14RivalWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosRoute14RivalWindowsProof.trace("R14_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Route 14 rival battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosRoute14RivalWindowsProof.mode
      return super unless stage
      KalosRoute14RivalWindowsProof.check(KalosRoute14RivalWindowsProof.battle_action? && LOADED.length==KalosRoute14RivalWindowsProof.completed,"unexpected or repeated Route 14 rival fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosRoute14RivalWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosRoute14RivalWindowsProof.trace("R14_SERENA_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosRoute14RivalWindowsProof.check(identity==[KalosRoute14RivalWindowsProof.identity] && raw==KalosRoute14RivalWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosRoute14RivalWindowsProof.mode
      return scene unless stage
      KalosRoute14RivalWindowsProof.check(KalosRoute14RivalWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosRoute14RivalWindowsProof.trace("R14_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosRoute14RivalWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosRoute14RivalWindowsProof.party_rows(@foes)==KalosRoute14RivalWindowsProof.expected && @foes.length==KalosRoute14RivalWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosRoute14RivalWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosRoute14RivalWindowsProof.trace("R14_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosRoute14RivalWindowsProof.trace("R14_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosRoute14RivalWindowsProof.trace("R14_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosRoute14RivalWindowsProof.trace("R14_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text.start_with?("You got $", "You picked up $")
      answer=super
      KalosRoute14RivalWindowsProof.trace("R14_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Route 14 rival battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosRoute14RivalWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosRoute14RivalWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosRoute14RivalWindowsProof.trace("R14_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosRoute14RivalWindowsProof.check(pick && @actions<=24,"invalid or repeated native Route 14 rival command")
      chosen=yield(pick)
      KalosRoute14RivalWindowsProof.check(chosen,"native Route 14 rival scene rejected #{attack} for #{foe.species}")
      KalosRoute14RivalWindowsProof.trace("R14_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosRoute14RivalWindowsProof.trace("R14_SERENA_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_ROUTE14_RIVAL_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/route14-rival-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact city/trail endpoints")
    city,trail=ids.values_at(*KEYS)
    rows=File.readlines("Data/route14-rival-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[city,25,1,5,8,trail,17,27,8]
    sign=[trail,16,23,3101,8]
    exit_route=[trail,17,27,2,2,city,25,1,2]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["D",sign],["F",sign],["R",sign],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Route 14 rival itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb].each { |f| load File.join(game,"Data",f) }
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
      !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym) && !$player.female?,
      "unexpected regional readiness or non-stock male avatar")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_laverre_trail.txt"),"scoped rival PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_R14_RIVAL_F,"Serena",0]
    @expected=[[:MEOWSTIC,35,1,1,:COMPETITIVE,%i[REFLECT LIGHTSCREEN THUNDERWAVE PSYCHIC]],
      [:ABSOL,35,0,1,:INTIMIDATE,%i[NIGHTSLASH CLOSECOMBAT PLAYROUGH SWORDSDANCE]],
      [:DELPHOX,37,0,1,:MAGICGUARD,%i[FLAMETHROWER PSYSHOCK GRASSKNOT NASTYPLOT]]]
    authored=GameData::Trainer.get(*@identity).pokemon
    compiled=authored.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]] }
    compiled_expected=@expected.map do |row|
      clean=row.dup
      clean[3]=nil unless clean[0]==:MEOWSTIC
      clean[4]=nil; clean[5]=nil
      clean
    end
    check(compiled.map { |row| row[5]=nil if row[5]==[]; row }==compiled_expected &&
      GameData::TrainerType.get(@identity.first).gender==1 && GameData::TrainerType.get(@identity.first).base_money==0 &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",1).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_M,"Calem",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RANGER,"Nash",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_HEX,"Anina",0).nil?,
      "expected only exact original Serena v0, base pay zero and original defaults: #{compiled.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.each do |move|
      check(lead.compatible_with_move?(move),"stock lead not natively compatible with #{move}")
      lead.learn_move(move)
      check(lead.hasMove?(move),"stock lead failed to retain #{move}")
    end
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,
      "native Route 14 rival battle not eligible")
    flags[gen::GRID]=gen::TRANSMITTING # Prior native console receipt.
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received","starter",laverre::RIVAL_RECEIPT]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh prior state required")
    keys.each { |key| flags[key]=true } # Independent native quiz receipts; no replay.
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified prior local Voltage receipt cannot be restored")
    flags[win]=true # Actual Clemont win 46807361904; no replay, payment or item.
    flags["starter"]="CHESPIN" # Actual opening choice 46581648432 / pinned scope 88aa5efcb315...
    check(laverre.rival_profile(flags,$player)==@identity,"authored starter did not select exact Serena v0")
    snapshot=Marshal.dump(flags)
    completed=Marshal.dump(flags.merge(laverre::RIVAL_RECEIPT=>"Serena:0"))
    achievements=Marshal.dump(state["achievements"])
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]; @prompts=[]; @completed=0
    check(laverre.method(:pbMessage).owner==Object && laverre.method(:pbConfirmMessage).owner==Object,
      "stock dialogue receiver unavailable")
    laverre.define_singleton_method(:pbMessage) { |text,*| KalosRoute14RivalWindowsProof.record(text) }
    laverre.define_singleton_method(:pbConfirmMessage) { |text,*| KalosRoute14RivalWindowsProof.confirm(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(city); $game_player.moveto(4,1)
    scene,old=Scene_Map.new,$scene
    visits=[]
    sign_text=_INTL("Trilha de Laverre. Use a passarela para seguir a pé, ou explore as lagoas com Surf.")
    after_text=_INTL("{1}: Sua equipe cresceu bastante. Laverre fica depois da trilha, ao norte.","Serena")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.arena_open? &&
        tower.voltage_open? && laverre.route_open? && !flags.key?(laverre::RIVAL_RECEIPT),
        "prior native receipts do not allow the optional fresh rival")
      trace("KALOS_NATIVE_R14_JOURNEY_AND_CHESPIN_RECEIPTS_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], shared_state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && laverre.flags.equal?(flags),
          flags: Marshal.dump(flags)==(@completed==1 ? completed : snapshot),
          readiness: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready?,
          prior: gen.combat_complete? && gen.power_online? && north.north_open? && tower.arena_open? &&
            tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
            !route.ready? && !surf.ready? && !surf.route_open? && !flags.key?(laverre::TREVOR_COMPARISON) &&
            !flags.key?("r14_tm06_received"),
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          payout: $player.money==money && $stats.battle_money_gained==money_stat && PAYOUT_MESSAGES.empty?,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          check(!$game_map.events.key?(1) && LOADED.empty? && OUTCOMES.empty? && @dialogue.empty? &&
            !flags.key?(laverre::RIVAL_RECEIPT),"rival already replayed or next city mounted")
          native_action(scene,row,"KALOS_R14_TRAIL_SIGN","trail_sign")
          check(@prompts==["D"] && @dialogue==[sign_text] && OUTCOMES.empty? && LOADED.empty? &&
            Marshal.dump(flags)==snapshot && $player.money==money,"decline unexpectedly fought, paid or advanced")
          trace("KALOS_NATIVE_R14_OPTIONAL_SERENA_DECLINED")
        when "F"
          native_action(scene,row,"KALOS_R14_TRAIL_SIGN","trail_sign",155)
          result=OUTCOMES.last
          trace("KALOS_NATIVE_R14_ACTUAL_SERENA_RESULT #{[result,flags[laverre::RIVAL_RECEIPT],@prompts,@dialogue,($player.money-money)].inspect.dump}")
          check(@prompts==%w[D F] && LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] &&
            result[2]>=3 && result[3..]==[[0,0,0],true] && flags[laverre::RIVAL_RECEIPT]=="Serena:0" &&
            Marshal.dump(flags)==completed && @dialogue==[sign_text,sign_text,after_text] &&
            $player.money==money && $stats.battle_money_gained==money_stat && PAYOUT_MESSAGES.empty?,
            "actual Serena outcome, exact optional receipt or stock zero payout missing: #{result.inspect}")
          @completed=1
          trace("KALOS_NATIVE_R14_SERENA_V0_THREE_NATIVE_KOS_ZERO_PAYOUT")
        when "R"
          native_action(scene,row,"KALOS_R14_TRAIL_SIGN","trail_sign")
          check(@prompts==%w[D F] && LOADED.length==1 && OUTCOMES.length==1 &&
            @dialogue==[sign_text,sign_text,after_text,sign_text] && Marshal.dump(flags)==completed &&
            $player.money==money && $stats.battle_money_gained==money_stat && PAYOUT_MESSAGES.empty?,
            "repeat lost the sign, started a rematch or duplicated progression")
          trace("KALOS_NATIVE_R14_REPEAT_SIGN_NO_REMATCH")
        when "T"
          if row[5]==trail
            gate(row,"R14",trail,17,27,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal LUMIOSE_NORTE" &&
              e.list.map { |c| [c.code,c.indent,c.parameters] }==[[201,0,[0,city,25,1,2,0]],[0,0,[]]],
              "authored Lumiose return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@completed==1 && rival_receipt_valid?(laverre,flags),"optional Route 14 rival scenario incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      laverre.singleton_class.send(:remove_method,:pbMessage,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[trail,city] && at==[city,4,1] && !laverre.ready? && !laverre.route_open? &&
          !north.ready? && !north.north_open? && !tower.ready? && !gen.ready? && !power.ready? && tower.voltage_open? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==completed &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native rival, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.rival_receipt_valid?(laverre,flags)
    laverre.route_open? && flags[laverre::RIVAL_RECEIPT]=="Serena:0"
  end

  def self.confirm(text)
    check(text==_INTL("{1}: Que tal uma revanche antes de atravessar o pântano?","Serena") &&
      ((@mode=="D" && @prompts.empty?) || (@mode=="F" && @prompts==["D"])),
      "unexpected original rival confirmation or replay")
    @prompts<<@mode
    @mode=="F"
  end

  def self.record(text)
    @dialogue<<text
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosLaverreTrail.route_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosLaverreTrail.route_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Route 14 port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreTrail.#{handler}"]],[0,[]]],"wrong authored Route 14 sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Route 14 sign did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Route 14 sign moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Route 14 sign stalled")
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
