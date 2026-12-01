# Original Ramos leader in the native Windows canopy with a single regional award.
module KalosCoumarineRamosWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_RAMOS_NATIVE_OK:THREE_KOS_PLANT_TM86_ONCE_NATIVE_RETURN"
  COUNTS={"W"=>77,"F"=>1,"R"=>1,"T"=>3}.freeze
  KEYS=%w[COUMARINE_ALTA GINASIO_COUMARINE COUMARINE_COPA].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Ramos QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  RIVAL="coumarine_rival_won".freeze
  PRIOR_CHAISE="coumarine_chaise_won".freeze
  PRIOR_TWIGGY="coumarine_twiggy_won".freeze
  WIN="coumarine_ramos_won".freeze
  REWARD="coumarine_tm86_received".freeze
  WEST="coumarine_trellis_west".freeze
  EAST="coumarine_trellis_east".freeze
  ATTACKS={JUMPLUFF: :ICEBEAM,WEEPINBELL: :PSYSTRIKE,GOGOAT: :ICEBEAM}.freeze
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
    foes.map { |p| [p.species,p.level,p.form,p.gender,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosCoumarineRamosWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosCoumarineRamosWindowsProof.trace("COUMARINE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Coumarine Ramos battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosCoumarineRamosWindowsProof.mode
      return super unless stage
      KalosCoumarineRamosWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Coumarine Ramos fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosCoumarineRamosWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_RAMOS_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosCoumarineRamosWindowsProof.check(identity==[KalosCoumarineRamosWindowsProof.identity] && raw==KalosCoumarineRamosWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosCoumarineRamosWindowsProof.mode
      return scene unless stage
      KalosCoumarineRamosWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_RAMOS_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosCoumarineRamosWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosCoumarineRamosWindowsProof.party_rows(@foes)==KalosCoumarineRamosWindowsProof.expected && @foes.length==3 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosCoumarineRamosWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Coumarine Ramos battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosCoumarineRamosWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosCoumarineRamosWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosCoumarineRamosWindowsProof.check(pick && @actions<=16,"invalid or repeated native Coumarine Ramos command")
      chosen=yield(pick)
      KalosCoumarineRamosWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosCoumarineRamosWindowsProof.trace("COUMARINE_RAMOS_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_RAMOS_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-ramos-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected three native Coumarine maps")
    hill,foyer,canopy=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-ramos-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"F"=>5,"R"=>5,"T"=>9}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    leader=[canopy,12,6,2101,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[foyer,14,3,2,8,canopy,12,15,8]],
          ["F",leader],["R",leader],["T",[canopy,12,15,1,2,foyer,14,3,2]],
          ["T",[foyer,14,22,1,2,hill,28,9,2]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Ramos itinerary")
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
    check(BlueRegions.award(state,"KALOS","RUMBLE"),"previous native Rumble receipt rejected")
    # Only earlier hosted receipts: rival, Chaise/west, Twiggy/east.
    flags.merge!(RIVAL=>true,PRIOR_CHAISE=>true,WEST=>true,PRIOR_TWIGGY=>true,EAST=>true)
    check(gym.gym_open? && gym.canopy_open? && !gym.plant_open? && !flags.key?(WIN) && !flags.key?(REWARD),
          "prior receipts did not open only the canopy")
    trace("COUMARINE_NATIVE_RAMOS_PRIOR_RECEIPTS_RESTORED_ONLY")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_coumarine_gym.txt"),"authored native Coumarine sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    @identity=[:BLUE_KALOS_RAMOS_LEADER,"Ramos",0]
    @expected=[[:JUMPLUFF,30,0,0,:CHLOROPHYLL,%i[GRASSKNOT ACROBATICS LEECHSEED]],
      [:WEEPINBELL,31,0,0,:CHLOROPHYLL,%i[GRASSKNOT ACID POISONPOWDER GASTROACID]],
      [:GOGOAT,34,0,0,:SAPSIPPER,%i[GRASSKNOT BULLDOZE TAKEDOWN]]]
    compiled=GameData::Trainer.get(*@identity).pokemon.map do |mon|
      [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]]
    end
    check(compiled==@expected && GameData::Trainer.try_get(:BLUE_KALOS_COUMARINE_RANGER_F,"Twiggy").nil? &&
          GameData::Trainer.try_get(:BLUE_KALOS_COUMARINE_RANGER_M,"Chaise").nil?,
          "wrong scoped Ramos roster #{compiled.inspect}")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock Mewtwo is not compatible with #{move}")
      lead.learn_move(move)
      check(lead.hasMove?(move),"native learn_move did not leave #{move} on the QA lead")
    end
    $player.party.replace([lead])
    able=$player.able_pokemon_count
    skip_switch=$game_switches[97]
    skips=BattleCreationHelperMethods.skip_battle?
    check(able==1 && skip_switch!=true && skips==false,
      "invalid native Ramos battle eligibility: able=#{able.inspect}, switch97=#{skip_switch.inspect}, skip=#{skips.inspect}")
    tm=GameData::Item.get(:TM86)
    check(tm.move==:GRASSKNOT && tm.is_machine? && tm.is_TR? && tm.field_use==5 &&
          tm.consumable==true && $bag.quantity(:TM86)==0,"pinned native Grass Knot reward has changed or was preloaded")
    expected_flags=Marshal.dump(flags)
    won_flags=Marshal.dump(flags.merge(WIN=>true,REWARD=>true))
    badges=$player.badges.dup
    before_ach=BlueRegions.local_achievements(state,"KALOS").dup
    check(before_ach==%w[BUG CLIFF RUMBLE],"wrong earlier Kalos local badges")
    expected_ach=Marshal.dump(state["achievements"])
    awarded=Marshal.load(expected_ach)
    awarded["KALOS"] << "PLANT"
    won_ach=Marshal.dump(awarded)
    expected_bag=Marshal.dump($bag)
    reward_preview=Marshal.load(expected_bag)
    check(reward_preview.add(:TM86,1),"copy of pre-fight bag cannot accept TM86")
    won_bag=Marshal.dump(reward_preview)
    @dialogue=[]
    check(gym.method(:pbMessage).owner==Object,"not the stock message receiver")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineRamosWindowsProof.record_message(text) }
    receiver=gym.method(:pbReceiveItem)
    check(receiver.owner==Object,"original stock reward receiver unavailable")
    @rewards=[]
    @receipt_messages=[]
    @receiving_reward=false
    gym.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      KalosCoumarineRamosWindowsProof.reward(receiver,item,quantity)
    end
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=gym::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"QA eligibility marker exists")
    $map_factory.setup(foyer); $game_player.moveto(14,22)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(marker,"wx") { |f| f.write(gym::READY_VALUE) }
      check(gym.ready? && gym.gym_open? && gym.canopy_open? && !gym.plant_open?,"local eligibility altered canopy or badge state")
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && gym.gym_open? && gym.canopy_open? && !surf.route_open? &&
          gym.plant_open? == flags.key?(WIN) && state.equal?($PokemonGlobal.blue_regions) &&
          Marshal.dump(state["achievements"])==expected_ach && Marshal.dump(flags)==expected_flags &&
          Marshal.dump($bag)==expected_bag && $player.badges==badges && $player.party==[lead] &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unexpected location, battle or story mutation")
        case op
        when "W"; walk(scene,*row)
        when "T"
          verify_canopy_gate(row,canopy) if row[5]==canopy
          transfer(scene,row)
          visits<<$game_map.map_id
          trace(row[5]==canopy ? "COUMARINE_RAMOS_NATIVE_ENTERED_CANOPY" :
               row[5]==foyer ? "COUMARINE_RAMOS_NATIVE_RETURNED_TRELLIS" : "COUMARINE_RAMOS_NATIVE_EXIT_TO_HILL")
        when "F"
          check(gym.ready? && LOADED.empty? && OUTCOMES.empty? &&
            !gym.plant_open? && @dialogue.empty?,"native Ramos state pre-won")
          runner=Thread.current
          watchdog=Thread.new do
            3.times do
              sleep 35
              trace("COUMARINE_RAMOS_STALLED_NATIVE_STACK #{(runner.backtrace || []).first(14).join(" | ").dump}")
            end
          end
          begin
            native_action(scene,row,"KALOS_LEADER_RAMOS","ramos",150)
          ensure
            watchdog.kill; watchdog.join
          end
          outcome=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=3 && outcome[3..]==[[0,0,0],true],"missing native Ramos three-KO win: #{OUTCOMES.inspect}")
          trace("COUMARINE_RAMOS_POST_BATTLE #{[gym.plant_open?,state["achievements"].fetch("KALOS"),flags[WIN],
            flags[REWARD],$bag.quantity(:TM86),@rewards,@dialogue,@receipt_messages].inspect.dump}")
          check(gym.plant_open? && flags[WIN]==true &&
            state["achievements"]["KALOS"].count("PLANT")==1,"missing exact one-time regional Plant award")
          check(@rewards==[[:TM86,1,1,true]] && flags[REWARD]==true && $bag.quantity(:TM86)==1,
            "missing exact stock single TM86 claim")
          check(@dialogue==[_INTL("Ramos: Vejamos como seus Pokémon cresceram nesta viagem."),
                            _INTL("Ramos: A Insígnia Planta é sua!")],"wrong authored leader dialogue")
          check(@receipt_messages.length==2 && @receipt_messages[0].start_with?("\\me[Machine get]") &&
            @receipt_messages[0].include?(GameData::Move.get(:GRASSKNOT).name) &&
            @receipt_messages[1].include?("<icon=bagPocket#{tm.pocket}>"),"wrong native Grass Knot acquisition/placement dialogue")
          expected_flags,expected_ach,expected_bag=won_flags,won_ach,won_bag
          trace("COUMARINE_RAMOS_NATIVE_THREE_KOS_PLANT_ONE_TM86")
        when "R"
          native_action(scene,row,"KALOS_LEADER_RAMOS","ramos")
          check(LOADED.length==1 && OUTCOMES.length==1 && @rewards==[[:TM86,1,1,true]] &&
            @dialogue.length==2 && @receipt_messages.length==2 && $bag.quantity(:TM86)==1,
            "repeat started fight or duplicated award/receipt dialogue")
          File.delete(marker)
          trace("COUMARINE_RAMOS_NATIVE_REPEAT_NO_REWARD")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      gym.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[canopy,foyer,hill] && at==[hill,27,9] && gym.gym_open? && gym.canopy_open? && !gym.ready? &&
          gym.plant_open? && !surf.route_open? && Marshal.dump(flags)==won_flags &&
          Marshal.dump(state["achievements"])==won_ach && Marshal.dump($bag)==won_bag &&
          state["achievements"]["KALOS"].count("PLANT")==1 && $bag.quantity(:TM86)==1 &&
          $player.badges==badges && $player.party==[lead],"failed native award, exit or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.reward(receiver,item,quantity)
    check(@mode=="F" && item==:TM86 && quantity==1 && @rewards.empty? &&
          $bag.quantity(:TM86)==0 && OUTCOMES.last&.first==1 && BlueKalosCoumarineGym.plant_open?,
          "early, wrong or repeated native original item delivery")
    check(!@receiving_reward && @receipt_messages.empty?,"duplicate or nested stock receipt")
    @receiving_reward=true
    begin
      result=receiver.call(item,quantity)
    ensure
      @receiving_reward=false
    end
    @rewards<<[item,quantity,$bag.quantity(:TM86),result]
    result
  end

  def self.record_message(text)
    (@receiving_reward ? @receipt_messages : @dialogue) << text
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

  def self.verify_canopy_gate(row,canopy)
    e=event(row,1)
    check(e.name=="Kalos Portal COUMARINE_COPA" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosCoumarineGym.canopy_open?"]],[201,1,[0,canopy,12,15,8,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosCoumarineGym.canopy_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong authored two-latch canopy door")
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
