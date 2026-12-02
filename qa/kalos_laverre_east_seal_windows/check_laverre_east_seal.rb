# Original Laverre east-wing twin battles and physical seal.
module KalosLaverreEastSealWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_EAST_SEAL_NATIVE_OK:WEST_RECEIPTS_ZERO_ONE_DENIED_TWO_REAL_KOS_EAST_SEAL_ONCE_ARENA_ELIGIBLE_RETURN"
  COUNTS={"W"=>108,"T"=>2,"D"=>1,"L"=>1,"O"=>1,"K"=>1,"S"=>1,"R"=>1}.freeze
  KEYS=%w[LAVERRE_GINASIO LAVERRE_ALA_LESTE].freeze
  def self.check(ok,msg); raise "Kalos Laverre East Seal QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "L"=>:linnea,"K"=>:katherine }.freeze
  ATTACKS={AROMATISSE: :PSYSTRIKE, SLURPUFF: :PSYSTRIKE}.freeze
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
      return super unless KalosLaverreEastSealWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native east wing battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosLaverreEastSealWindowsProof.mode
      return super unless stage
      KalosLaverreEastSealWindowsProof.check(KalosLaverreEastSealWindowsProof.battle_action? && LOADED.length==KalosLaverreEastSealWindowsProof.completed,"unexpected or repeated east wing fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosLaverreEastSealWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosLaverreEastSealWindowsProof.check(identity==[KalosLaverreEastSealWindowsProof.identity] && raw==KalosLaverreEastSealWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosLaverreEastSealWindowsProof.mode
      return scene unless stage
      KalosLaverreEastSealWindowsProof.check(KalosLaverreEastSealWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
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
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosLaverreEastSealWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosLaverreEastSealWindowsProof.party_rows(@foes)==KalosLaverreEastSealWindowsProof.expected && @foes.length==KalosLaverreEastSealWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosLaverreEastSealWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text.start_with?("You got $", "You picked up $")
      answer=super
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native east wing battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosLaverreEastSealWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosLaverreEastSealWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosLaverreEastSealWindowsProof.check(pick && @actions<=24,"invalid or repeated native east wing command")
      chosen=yield(pick)
      KalosLaverreEastSealWindowsProof.check(chosen,"native east wing scene rejected #{attack} for #{foe.species}")
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosLaverreEastSealWindowsProof.trace("LAVERRE_EAST_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_EAST_SEAL_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-east-seal-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact vestibule/east endpoints")
    lobby,east=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-east-seal-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"L"=>5,"O"=>5,"K"=>5,"S"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[lobby,17,6,3,6,east,14,15,8]
    seal=[east,16,6,3303,8]
    linnea=[east,7,9,3301,8]
    katherine=[east,14,8,3302,8]
    exit_route=[east,14,15,2,2,lobby,17,6,4]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["D",seal],["L",linnea],["O",seal],
      ["K",katherine],["S",seal],["R",seal],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored east-wing itinerary")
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
      !laverre.ready? && !laverre.route_open? && !services.ready? && !gym.ready? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosBallFactory),
      "unexpected service or battle readiness before detached setup")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_laverre_gym.txt"),"scoped west PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    kind=:BLUE_KALOS_LAVERRE_FURISODE
    @identity={"L"=>[kind,"Linnea",0],"K"=>[kind,"Katherine",0]}
    @expected={
      "L"=>[[:AROMATISSE,40,0,1,:LINGERINGAROMA,%i[MOONBLAST WISH PROTECT HEALBELL]]],
      "K"=>[[:SLURPUFF,40,0,1,:UNBURDEN,%i[PLAYROUGH DRAINPUNCH FRUSTRATION BELLYDRUM]]]
    }
    pay=@identity.map do |op,profile|
      authored=GameData::Trainer.get(*profile).pokemon
      compiled=authored.map { |m| [m[:species],m[:level],m[:form] || 0,m[:gender]] }
      check(compiled==@expected.fetch(op).map { |p| p[0,4] } &&
        authored.all? { |m| !m[:ability] && (m[:moves].nil? || m[:moves].empty?) },
        "original east roster/default attributes changed for #{op}: #{compiled.inspect}")
      [op,GameData::TrainerType.get(kind).base_money*authored.map { |m| m.fetch(:level) }.max]
    end.to_h
    check(pay=={"L"=>2_880,"K"=>2_880} &&
      GameData::Trainer.try_get(kind,"Blossom",0).nil? && GameData::Trainer.try_get(kind,"Kali",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_VALERIE_LEADER,"Valerie",0).nil?,"exact scope or east native payout changed")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock lead not natively compatible with #{move}")
      lead.learn_move(move) unless lead.hasMove?(move)
    end
    check(ATTACKS.values.uniq.all? { |move| lead.hasMove?(move) },"stock lead lost a test input move")
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,
      "native east wing battle not eligible")
    flags[gen::GRID]=gen::TRANSMITTING
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    west=[gym::TRAINERS.fetch(:blossom)[1],gym::TRAINERS.fetch(:kali)[1],gym::SEALS.fetch(:west)[0]]
    east_key=gym::SEALS.fetch(:east)[0]
    linnea_key=gym::TRAINERS.fetch(:linnea)[1]
    katherine_key=gym::TRAINERS.fetch(:katherine)[1]
    future=["laverre_valerie_won","laverre_tm99_received"]
    check((keys+[win,"prism_tm24_received",east_key,linnea_key,katherine_key]+west+future).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"native east wing checkpoint not fresh")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional Voltage cannot be restored")
    flags[win]=true
    west.each { |key| flags[key]=true } # Verified Blossom, Kali and original west seal in 46820726422; no replay or payout.
    phases=[flags,flags.merge(linnea_key=>true),flags.merge(linnea_key=>true,katherine_key=>true),
            flags.merge(linnea_key=>true,katherine_key=>true,east_key=>true)].map { |v| Marshal.dump(v) }
    achievements=Marshal.dump(state["achievements"])
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]; @completed=0; phase=0; total=0
    no_seal=_INTL("O selo não reage. Ainda há treinadoras desta ala para vencer.")
    yes_seal=_INTL("Você ativou o selo desta ala.")
    check(gym.method(:pbMessage).owner==Object,"stock dialogue unavailable")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosLaverreEastSealWindowsProof.record(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(lobby); $game_player.moveto(10,14)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && gym.gym_open? && !gym.arena_open?,
        "earlier certified receipts only permit entry")
      check(west.all? { |key| flags[key]==true },"independent west receipts were not restored")
      trace("KALOS_NATIVE_LAVERRE_EAST_WEST_RECEIPTS_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], shared: state.equal?($PokemonGlobal.blue_regions) && services.flags.equal?(flags) && gym.flags.equal?(flags),
          flags: Marshal.dump(flags)==phases[phase] && west.all? { |key| flags[key]==true } && future.none? { |k| flags.key?(k) },
          ready: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? && gym.ready? && !services.ready?,
          gate: gen.power_online? && tower.voltage_open? && laverre.route_open? && gym.gym_open? &&
            gym.arena_open? == (phase==3) && !gym.fairy_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          scope: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosBallFactory) &&
            !route.ready? && !surf.ready? && !surf.route_open? && !flags.key?(laverre::RIVAL_RECEIPT),
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          payout: $player.money==money+total && $stats.battle_money_gained==money_stat+total,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D","O"
          expected=op=="D" ? [no_seal] : [no_seal,no_seal]
          check((op=="D" && phase==0) || (op=="O" && phase==1),"incorrect pre-seal progress")
          native_action(scene,row,"KALOS_FAIRY_EAST_SEAL","seal(:east)")
          check(@dialogue==expected && !flags.key?(east_key) && Marshal.dump(flags)==phases[phase] &&
            LOADED.length==@completed && OUTCOMES.length==@completed,"unearned east seal or missing refusal")
          trace("KALOS_NATIVE_LAVERRE_EAST_SEAL_DENIED_WITH_#{phase}_WIN")
        when "L","K"
          expected_kos=1
          name=op=="L" ? "KALOS_FAIRY_LINNEA" : "KALOS_FAIRY_KATHERINE"
          handler=op=="L" ? "battle(:linnea)" : "battle(:katherine)"
          native_action(scene,row,name,handler,105)
          result=OUTCOMES.last; total+=pay.fetch(op)
          check(LOADED.length==phase+1 && OUTCOMES.length==phase+1 && result[0,2]==[1,1] &&
            result[2]>=expected_kos && result[3..]==[Array.new(expected_kos,0),true] &&
            Marshal.dump(flags)==phases[phase+1] && !flags.key?(east_key) && !gym.arena_open? &&
            $player.money==money+total && $stats.battle_money_gained==money_stat+total &&
            PAYOUT_MESSAGES.length==phase+1 && PAYOUT_MESSAGES.last==_INTL("You got ${1} for winning!",pay.fetch(op).to_s_formatted),
            "east original fight/unique flag/payout mismatch for #{op}: #{result.inspect}")
          @completed+=1; phase+=1
          trace("KALOS_NATIVE_LAVERRE_EAST_#{name}_REAL_KOS=#{expected_kos} PAYOUT=#{pay.fetch(op)}")
        when "S"
          check(phase==2 && @completed==2 && !flags.key?(east_key),"seal activation not after both true wins")
          native_action(scene,row,"KALOS_FAIRY_EAST_SEAL","seal(:east)")
          check(@dialogue==[no_seal,no_seal,yes_seal] && flags[east_key]==true &&
            Marshal.dump(flags)==phases[3] && gym.arena_open? && !gym.fairy_open? &&
            !$game_map.events.key?(3),"real panel did not grant exactly east seal or mounted later door")
          phase=3
          trace("KALOS_NATIVE_LAVERRE_EAST_SEAL_ONCE_ARENA_ELIGIBLE_NOT_MOUNTED")
        when "R"
          native_action(scene,row,"KALOS_FAIRY_EAST_SEAL","seal(:east)")
          check(phase==3 && @dialogue==[no_seal,no_seal,yes_seal] && Marshal.dump(flags)==phases[3] &&
            $player.money==money+total && LOADED.length==2 && OUTCOMES.length==2,
            "repeated panel paid, created another battle or duplicated state")
        when "T"
          destination=row[5]==east ? ["LAVERRE_ALA_LESTE",east,14,15,8] : ["LAVERRE_GINASIO",lobby,17,6,4]
          verify_direct(row,*destination)
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(phase==3 && @completed==2 && total==5_760 && gym.arena_open? && !gym.fairy_open?,
        "east wing native proof incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gym.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[east,lobby] && at==[lobby,10,14] && !gym.ready? && !gym.gym_open? && !gym.arena_open? &&
          !gym.fairy_open? && !laverre.ready? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==phases[3] &&
          $player.money==money+5_760 && $stats.battle_money_gained==money_stat+5_760 && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed exact native east seal, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue<<text
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored east wing direct portal changed")
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreGym.#{handler}"]],[0,[]]],"wrong authored Laverre east wing interaction")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Laverre east wing interaction did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Laverre east wing interaction moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Laverre east wing interaction stalled")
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
