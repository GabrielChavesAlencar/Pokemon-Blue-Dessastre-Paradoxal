# Actual Power Plant lobby and entrance Flare; no corridor entry.
module KalosPowerLobbyWindowsProof
  MARKER="KALOS_WINDOWS_POWER_LOBBY_NATIVE_OK:REAL_ENTRY_LOBBY_TWO_KOS_HALL_UNLOCK_RETURN"
  COUNTS={"W"=>63,"T"=>2,"D"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[R13_SUL USINA_ENTRADA USINA_CORREDOR].freeze
  def self.check(ok,msg); raise "Kalos Power Lobby QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  WIN="power_plant_entrance_won".freeze
  ATTACKS={SCRAGGY: :DAZZLINGGLEAM,CROAGUNK: :PSYSTRIKE}.freeze
  LOADED=[]; OUTCOMES=[]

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
      return super unless KalosPowerLobbyWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosPowerLobbyWindowsProof.trace("COUMARINE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Power lobby battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosPowerLobbyWindowsProof.mode
      return super unless stage
      KalosPowerLobbyWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Power lobby fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosPowerLobbyWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosPowerLobbyWindowsProof.trace("POWER_LOBBY_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosPowerLobbyWindowsProof.check(identity==[KalosPowerLobbyWindowsProof.identity] && raw==KalosPowerLobbyWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosPowerLobbyWindowsProof.mode
      return scene unless stage
      KalosPowerLobbyWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosPowerLobbyWindowsProof.trace("POWER_LOBBY_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosPowerLobbyWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosPowerLobbyWindowsProof.party_rows(@foes)==KalosPowerLobbyWindowsProof.expected && @foes.length==2 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosPowerLobbyWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosPowerLobbyWindowsProof.trace("COUMARINE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosPowerLobbyWindowsProof.trace("COUMARINE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosPowerLobbyWindowsProof.trace("COUMARINE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosPowerLobbyWindowsProof.trace("COUMARINE_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosPowerLobbyWindowsProof.trace("COUMARINE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Power lobby battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosPowerLobbyWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosPowerLobbyWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosPowerLobbyWindowsProof.trace("COUMARINE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosPowerLobbyWindowsProof.check(pick && @actions<=16,"invalid or repeated native Power lobby command")
      chosen=yield(pick)
      KalosPowerLobbyWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosPowerLobbyWindowsProof.trace("COUMARINE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosPowerLobbyWindowsProof.trace("POWER_LOBBY_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_POWER_LOBBY_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/power-lobby-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected three native bridge maps")
    south,lobby,hall=ids.values_at(*KEYS)
    rows=File.readlines("Data/power-lobby-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    foe=[lobby,9,6,2601,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[south,6,11,2,8,lobby,9,13,8]],
      ["D",[lobby,9,2,2,8]],["F",foe],["R",foe],["T",[lobby,9,13,1,2,south,6,11,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored lobby itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb].each { |f| load File.join(game,"Data",f) }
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
    gym=BlueKalosCoumarineGym; route=BlueKalosRoute13Fly; power=BlueKalosPowerPlant
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"previous badges rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,
      "coumarine_ramos_won"=>true,"r13_north_burn_heal"=>true,power::TRAINERS[:bridge][2]=>true,power::PASS=>true)
    check(power.flags.equal?(flags) && route.route_open? && !power.ready? && !power.access_open? &&
          !power.hall_open? && !flags.key?(WIN),"wrong previous authentic bridge/pass checkpoint")
    trace("KALOS_NATIVE_LOBBY_PRIOR_BRIDGE_AND_PASS_RESTORED_NOT_REPLAYED")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_power_plant.txt"),"authored lobby PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_POWER_FLARE_M,"Recruta",1]
    @expected=[[:SCRAGGY,32,0,0],[:CROAGUNK,32,0,0]]
    compiled=GameData::Trainer.get(*@identity).pokemon.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender]] }
    check(compiled==@expected && GameData::Trainer.try_get(:BLUE_KALOS_POWER_FLARE_M,"Recruta",0).nil?,
      "wrong exact scoped lobby roster: #{compiled.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock lead not natively compatible with #{move}")
      lead.learn_move(move)
      check(lead.hasMove?(move),"stock lead failed to learn #{move}")
    end
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true &&
      !BattleCreationHelperMethods.skip_battle?,"native lobby combat not eligible")
    snapshot=Marshal.dump(flags); won=Marshal.dump(flags.merge(WIN=>true))
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"])
    @dialogue=[]
    check(power.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    power.define_singleton_method(:pbMessage) { |text,*| KalosPowerLobbyWindowsProof.record(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=power::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"plant marker already exists")
    $map_factory.setup(south); $game_player.moveto(14,1)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(marker,"wx") { |f| f.write(power::READY_VALUE) }
      check(power.access_open? && !power.hall_open? && power.crisis_phase==:lobby_contested,
        "prior pass should open only the lobby")
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(flags)==snapshot &&
          power.ready? && power.access_open? && power.hall_open? == flags.key?(WIN) &&
          fly_disabled?(route) && !route.ready? && !surf.ready? && !surf.route_open? &&
          $game_map.map_id!=hall && $player.badges==badges && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && $player.party==[lead] && $PokemonGlobal.partner.nil? &&
          $game_temp.battle_rules.empty?,"unexpected map, story, battle or inventory change")
        case op
        when "W"; walk(scene,*row)
        when "T"
          gate(row,"access","USINA_ENTRADA",lobby,9,13,8) if row[5]==lobby
          transfer(scene,row); visits<<$game_map.map_id
          trace(row[5]==lobby ? "KALOS_NATIVE_PLANT_LOBBY_REAL_ENTRY" : "KALOS_NATIVE_PLANT_LOBBY_RETURN_SOUTH")
        when "D"
          check(!power.hall_open? && power.crisis_phase==:lobby_contested,"inner port already open")
          closed(scene,row,hall)
          check(@dialogue==[_INTL("O recruta na portaria está bloqueando o acesso à próxima ala.")],
            "native cold hall gate omitted original lobby instruction")
          trace("KALOS_NATIVE_PLANT_HALL_PORT_REFUSED_BEFORE_LOBBY_FIGHT")
        when "F"
          check(LOADED.empty? && OUTCOMES.empty? && !flags.key?(WIN),"lobby pre-won")
          native_action(scene,row,"KALOS_POWER_LOBBY_FLARE","battle(:entrance)",135)
          result=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && result[0,2]==[1,1] &&
            result[2]>=2 && result[3..]==[[0,0],true] && flags[WIN]==true &&
            power.hall_open? && power.crisis_phase==:entry_corridor_contested &&
            !flags.key?(power::TRAINERS[:corridor][2]) && @dialogue.length==1,
            "native lobby two-KO win or authentic hall eligibility missing")
          snapshot=won
          trace("KALOS_NATIVE_PLANT_LOBBY_TWO_KOS_HALL_ELIGIBLE_ONLY")
        when "R"
          native_action(scene,row,"KALOS_POWER_LOBBY_FLARE","battle(:entrance)")
          check(LOADED.length==1 && OUTCOMES.length==1 && @dialogue.length==1,"unexpected lobby rematch")
        end
      end
      check(power.hall_open? && power.crisis_phase==:entry_corridor_contested,
        "wanted prior receipt for later hall entry, not actual entry")
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      power.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[lobby,south] && at==[south,14,1] && !power.ready? && fly_disabled?(route) &&
          Marshal.dump($bag)==bag && Marshal.dump(flags)==won && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed lobby/return isolation")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue << text
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,key,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosPowerPlant.#{key}_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosPowerPlant.#{key}_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored #{key} port")
    e
  end

  def self.closed(scene,row,hall)
    map,x,y,_id,d=row
    e=gate(row,"hall","USINA_CORREDOR",hall,6,17,8)
    $game_map.events.each_value(&:clear_starting)
    check($game_player.passable?(x,y,d),"authored gate not approachable")
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update; $game_player.update
    end
    check(e.starting,"cannot touch actual gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check($game_map.map_id==map,"gate moved player into hall without fight")
      break if !e.starting && !$game_system.map_interpreter.running? && !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"denial did not settle")
    end
    check(at==[map,9,1],"denial did not settle at original threshold")
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosPowerPlant.#{handler}"]],[0,[]]],"wrong authored Route 13 event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Route 13 action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Route 13 interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Route 13 action stalled")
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
