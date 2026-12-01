# First Coumarine Gym trainer and west latch; native canopy must stay closed.
module KalosCoumarineChaiseWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_CHAISE_NATIVE_OK:REAL_KO_WEST_LATCH_ONCE_CANOPY_CLOSED"
  COUNTS={"W"=>68,"G"=>1,"F"=>1,"R"=>1,"L"=>1,"S"=>1,"D"=>1,"T"=>1}.freeze
  KEYS=%w[COUMARINE_ALTA GINASIO_COUMARINE COUMARINE_COPA].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Chaise QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  RIVAL="coumarine_rival_won".freeze
  WIN="coumarine_chaise_won".freeze
  WEST="coumarine_trellis_west".freeze
  EAST="coumarine_trellis_east".freeze
  ATTACKS={SIMISAGE: :PSYSTRIKE}.freeze
  LOADED=[]
  OUTCOMES=[]

  def self.prior_record(state,flags,rail,surf)
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
  end
  def self.mode; @mode; end
  def self.expected; @expected; end
  def self.identity; @identity; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.gender] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosCoumarineChaiseWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosCoumarineChaiseWindowsProof.trace("COUMARINE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Coumarine Chaise battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosCoumarineChaiseWindowsProof.mode
      return super unless stage
      KalosCoumarineChaiseWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Coumarine Chaise fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosCoumarineChaiseWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_CHAISE_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosCoumarineChaiseWindowsProof.check(identity==[KalosCoumarineChaiseWindowsProof.identity] && raw==KalosCoumarineChaiseWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosCoumarineChaiseWindowsProof.mode
      return scene unless stage
      KalosCoumarineChaiseWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_CHAISE_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosCoumarineChaiseWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosCoumarineChaiseWindowsProof.party_rows(@foes)==KalosCoumarineChaiseWindowsProof.expected && @foes.length==1 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosCoumarineChaiseWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Coumarine Chaise battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosCoumarineChaiseWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosCoumarineChaiseWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosCoumarineChaiseWindowsProof.check(pick && @actions<=16,"invalid or repeated native Coumarine Chaise command")
      chosen=yield(pick)
      KalosCoumarineChaiseWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosCoumarineChaiseWindowsProof.trace("COUMARINE_CHAISE_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_CHAISE_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-chaise-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected three native Coumarine maps")
    hill,foyer,canopy=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-chaise-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"G"=>5,"F"=>5,"R"=>5,"L"=>5,"S"=>5,"D"=>5,"T"=>9}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    trainer=[foyer,7,16,2102,8]; latch=[foyer,6,5,2106,8]
    check(rows.reject { |op,_| op=="W" }==[["G",[foyer,14,21,2101,8]],["F",trainer],["R",trainer],
          ["L",latch],["S",latch],["D",[foyer,14,3,2,8]],["T",[foyer,14,22,1,2,hill,28,9,2]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Chaise itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    surf=BlueKalosRoute12Surf
    gym=BlueKalosCoumarineGym
    prior_record(state,flags,rail,surf)
    check(gym.flags.equal?(flags) && !gym.ready? && !gym.gym_open? && !gym.canopy_open? &&
          !flags.key?(RIVAL) && !flags.key?("coumarine_ramos_won") &&
          !BlueRegions.local_achievements(state,"KALOS").include?("PLANT"),"cold outdoor Gym state invalid")
    flags[RIVAL]=true # Restored exact receipt from the separate native rival/foyer proof.
    check(gym.gym_open? && !gym.canopy_open? && !flags.key?(WIN) && !flags.key?(WEST) && !flags.key?(EAST),
          "previous rival victory did not expose precisely the foyer")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_coumarine_gym.txt"),"authored native Coumarine sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_COUMARINE_RANGER_M,"Chaise",0]
    @expected=[[:SIMISAGE,32,0,0]]
    compiled=GameData::Trainer.get(*@identity).pokemon.map do |mon|
      [mon[:species],mon[:level],mon[:form] || 0,mon[:gender]]
    end
    check(compiled==@expected && GameData::Trainer.try_get(:BLUE_KALOS_COUMARINE_RANGER_M,"Maurice").nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_RAMOS_LEADER,"Ramos").nil?,"wrong scoped first ranger roster: #{compiled.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    check(lead.compatible_with_move?(:PSYSTRIKE),"stock Mewtwo is not natively compatible with Psystrike")
    lead.learn_move(:PSYSTRIKE)
    check(lead.hasMove?(:PSYSTRIKE),"native learn_move did not leave Psystrike on the Chaise QA lead")
    $player.party.replace([lead])
    able=$player.able_pokemon_count
    skip_switch=$game_switches[97]
    skips=BattleCreationHelperMethods.skip_battle?
    check(able==1 && skip_switch!=true && skips==false,
      "invalid native Chaise battle eligibility: able=#{able.inspect}, switch97=#{skip_switch.inspect}, skip=#{skips.inspect}")
    expected_flags=Marshal.dump(flags)
    won_flags=Marshal.dump(flags.merge(WIN=>true))
    latched_flags=Marshal.dump(flags.merge(WIN=>true,WEST=>true))
    badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"]); bag=Marshal.dump($bag)
    @dialogue=[]
    check(gym.method(:pbMessage).owner==Object,"not the stock message receiver")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineChaiseWindowsProof.record_message(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=gym::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"QA eligibility marker exists")
    $map_factory.setup(foyer); $game_player.moveto(14,22)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(marker,"wx") { |f| f.write(gym::READY_VALUE) }
      check(gym.ready? && gym.gym_open? && !gym.canopy_open?,"local eligibility altered canopy gate")
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && gym.gym_open? && !gym.canopy_open? && !surf.route_open? && !gym.plant_open? &&
          state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump(flags)==expected_flags && Marshal.dump($bag)==bag &&
          $player.badges==badges && $player.party==[lead] && $PokemonGlobal.partner.nil? &&
          $game_temp.battle_rules.empty?,"unexpected location, battle or story mutation")
        case op
        when "W"; walk(scene,*row)
        when "G"
          native_action(scene,row,"KALOS_RAMOS_GUIDE","guide")
          check(@dialogue==[_INTL("Há uma trava da treliça em cada trilha. Depois de acionar as duas, siga pela subida ao norte para chegar à copa.")],"native foyer guide missing")
          trace("COUMARINE_NATIVE_GUIDE_BOTH_LATCHES")
        when "F"
          check(gym.ready? && LOADED.empty? && OUTCOMES.empty? && !flags.key?(WIN),"first ranger state pre-won")
          runner=Thread.current
          watchdog=Thread.new do
            3.times do
              sleep 35
              trace("COUMARINE_CHAISE_STALLED_NATIVE_STACK #{(runner.backtrace || []).first(14).join(" | ").dump}")
            end
          end
          begin
            native_action(scene,row,"KALOS_RAMOS_CHAISE","ranger(:chaise)",120)
          ensure
            watchdog.kill; watchdog.join
          end
          outcome=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=1 && outcome[3..]==[[0],true] && flags[WIN]==true && !gym.canopy_open?,
            "Chaise KO/victory did not complete naturally")
          expected_flags=won_flags
          trace("COUMARINE_REAL_CHAISE_SIMISAGE_KO")
        when "R"
          native_action(scene,row,"KALOS_RAMOS_CHAISE","ranger(:chaise)")
          check(LOADED.length==1 && OUTCOMES.length==1 && @dialogue.length==1,"repeat caused second battle or dialogue")
          trace("COUMARINE_CHAISE_REPEAT_NO_REMATCH")
        when "L"
          check(!flags.key?(WEST) && !flags.key?(EAST),"west/east latch pre-owned")
          native_action(scene,row,"KALOS_RAMOS_WEST_LATCH","latch(:west)")
          check(flags[WEST]==true && !flags.key?(EAST) && !gym.canopy_open? &&
            @dialogue.last==_INTL("A primeira trava abriu. Ainda falta a outra."),"wrong exact west latch state")
          expected_flags=latched_flags
          trace("COUMARINE_WEST_LATCH_SET_EAST_UNTOUCHED")
        when "S"
          native_action(scene,row,"KALOS_RAMOS_WEST_LATCH","latch(:west)")
          check(@dialogue.length==2 && !gym.canopy_open? && Marshal.dump(flags)==expected_flags,"west latch repeat changed state")
        when "D"
          check(gym.ready?,"canopy denial must be tested with readiness still present")
          deny_door(scene,row,canopy)
          check(@dialogue.length==3 && @dialogue.last==_INTL("Para abrir a subida à copa, acione uma trava na trilha a oeste e a outra na trilha a leste."),
                "real canopy denial did not give exact two-latch requirement")
          trace("COUMARINE_NATIVE_CANOPY_DOOR_DENIED_AFTER_ONE_LATCH")
        when "T"
          transfer(scene,row)
          trace("COUMARINE_NATIVE_TRELLIS_EXIT_TO_HILL")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      gym.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(at==[hill,27,9] && gym.gym_open? && !gym.canopy_open? && !gym.ready? && !gym.plant_open? &&
          !surf.route_open? && Marshal.dump(flags)==latched_flags && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && $player.badges==badges && $player.party==[lead],"failed native exit or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record_message(text)
    @dialogue << text
  end

  def self.native_action(scene,row,name,callback,seconds=8)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosCoumarineGym.#{callback}"]],[0,[]]],"wrong authored regional action")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native regional action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"event moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native regional action did not settle")
    end
  end

  def self.deny_door(scene,row,canopy)
    map,x,y,_id,d=row
    e=event(row,1)
    check(e.name=="Kalos Portal COUMARINE_COPA" &&
      e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosCoumarineGym.canopy_open?"]],[201,1,[0,canopy,12,15,8,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosCoumarineGym.canopy_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong authored rival-gated canopy door")
    $game_map.events.each_value(&:clear_starting)
    check($game_player.passable?(x,y,d),"authored touch doorway not approachable")
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update; $game_player.update
    end
    check(e.starting,"did not step on real canopy doorway")
    due=System.uptime+8
    loop do
      frame(scene)
      check($game_map.map_id==map,"native refusal unexpectedly entered canopy")
      break if !e.starting && !$game_system.map_interpreter.running? && !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native canopy refusal did not settle")
    end
    check(at==[map,14,2],"refusal did not settle on original outdoor threshold")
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
