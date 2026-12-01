# Authored Coumarine rival in the stock Windows battle engine and two physical doors.
module KalosCoumarineRivalWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_RIVAL_NATIVE_OK:REAL_RIVAL_WIN_FOYER_AND_RETURN"
  COUNTS={"W"=>42,"F"=>1,"R"=>1,"T"=>2}.freeze
  KEYS=%w[COUMARINE_ALTA GINASIO_COUMARINE].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Rival QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  WIN="coumarine_rival_won".freeze
  PARTY=[
    [:MEOWSTIC,31,:KEENEYE,%i[PSYBEAM FAKEOUT DISARMINGVOICE LIGHTSCREEN]],
    [:ABSOL,31,:SUPERLUCK,%i[SLASH BITE QUICKATTACK]],
    [:BRAIXEN,33,:BLAZE,%i[PSYBEAM FIRESPIN]]
  ].freeze
  ATTACKS={MEOWSTIC: :CRUNCH,ABSOL: :AURASPHERE,BRAIXEN: :EARTHPOWER}.freeze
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
      return super unless KalosCoumarineRivalWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosCoumarineRivalWindowsProof.trace("COUMARINE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Coumarine rival battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosCoumarineRivalWindowsProof.mode
      return super unless stage
      KalosCoumarineRivalWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Coumarine rival fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosCoumarineRivalWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_RIVAL_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosCoumarineRivalWindowsProof.check(identity==[KalosCoumarineRivalWindowsProof.identity] && raw==KalosCoumarineRivalWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosCoumarineRivalWindowsProof.mode
      return scene unless stage
      KalosCoumarineRivalWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_RIVAL_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosCoumarineRivalWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosCoumarineRivalWindowsProof.party_rows(@foes)==KalosCoumarineRivalWindowsProof.expected && @foes.length==3 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosCoumarineRivalWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Coumarine rival battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosCoumarineRivalWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosCoumarineRivalWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosCoumarineRivalWindowsProof.check(pick && @actions<=16,"invalid or repeated native Coumarine rival command")
      chosen=yield(pick)
      KalosCoumarineRivalWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosCoumarineRivalWindowsProof.trace("COUMARINE_RIVAL_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_RIVAL_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-rival-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected two native Coumarine maps")
    hill,foyer=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-rival-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"F"=>5,"R"=>5,"T"=>9}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    rival=[hill,27,11,2101,8]
    check(rows.reject { |op,_| op=="W" }==[["F",rival],["R",rival],
          ["T",[hill,28,9,3,8,foyer,14,22,8]],["T",[foyer,14,22,1,2,hill,28,9,2]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored rival itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosShalourTower.rb KalosCoumarineGym.rb].each { |f| load File.join(game,"Data",f) }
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
          !flags.key?("coumarine_rival_won") && !flags.key?("coumarine_ramos_won") &&
          !BlueRegions.local_achievements(state,"KALOS").include?("PLANT"),"cold outdoor Gym state invalid")
    flags["starter"]="CHESPIN" # Same previously proven authentic opening/Council test path.
    check(BlueKalosShalourTower::RIVAL_PARTY.fetch(flags["starter"])==0,"wrong original variant")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_coumarine_gym.txt"),"authored native Coumarine sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    female=$player.female?
    @identity=female ? [:BLUE_KALOS_COUMARINE_RIVAL_M,"Calem",0] : [:BLUE_KALOS_COUMARINE_RIVAL_F,"Serena",0]
    @expected=PARTY.each_with_index.map do |(species,level,ability,moves),i|
      [species,level,(i==0 && !female ? 1 : 0),(i==0 && !female ? 1 : 0),ability,moves]
    end
    compiled=GameData::Trainer.get(*@identity).pokemon.map do |mon|
      [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]]
    end
    check(compiled==@expected,"wrong compiled authored Coumarine roster #{compiled.inspect}")
    check(GameData::Trainer.try_get(:BLUE_KALOS_RAMOS_LEADER,"Ramos",0).nil?,"out of scope Ramos has been compiled")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.each { |move| lead.learn_move(move) }
    $player.party.replace([lead])
    check(ATTACKS.values.all? { |move| lead.compatible_with_move?(move) && lead.hasMove?(move) } &&
      $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle? && BlueKalosOpening.has_partner?,"invalid native rival preflight")
    before_flags=Marshal.dump(flags)
    won_flags=Marshal.dump(flags.merge(WIN=>true))
    badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"]); bag=Marshal.dump($bag)
    @dialogue=[]
    check(gym.method(:pbMessage).owner==Object,"not the stock message receiver")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineRivalWindowsProof.record_message(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=gym::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"QA eligibility marker exists")
    $map_factory.setup(hill); $game_player.moveto(9,10)
    scene,old=Scene_Map.new,$scene
    visits=0
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && !gym.canopy_open? && !surf.route_open? && !gym.plant_open? &&
          state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump(flags)==(LOADED.empty? ? before_flags : won_flags) &&
          Marshal.dump($bag)==bag && $player.badges==badges && $player.party==[lead] &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unexpected location, battle or story mutation")
        case op
        when "W"; walk(scene,*row)
        when "F"
          check(!gym.gym_open? && !gym.ready? && @dialogue.empty? && LOADED.empty? && OUTCOMES.empty?,"rival condition pre-opened")
          File.open(marker,"wx") { |f| f.write(gym::READY_VALUE) }
          check(gym.ready? && !gym.gym_open?,"local eligibility alone falsely opens the door")
          runner=Thread.current
          watchdog=Thread.new do
            3.times do
              sleep 35
              trace("COUMARINE_STALLED_NATIVE_STACK #{(runner.backtrace || []).first(14).join(" | ").dump}")
            end
          end
          begin
            rival_action(scene,row,120)
          ensure
            watchdog.kill; watchdog.join
          end
          outcome=OUTCOMES.last
          name=@identity[1]
          check(LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=3 && outcome[3..]==[[0,0,0],true] && flags[WIN]==true && gym.gym_open? &&
            @dialogue==[_INTL("{1}: Vamos disputar outra batalha aqui, antes do ginásio!",name),
                        _INTL("{1}: Foi uma boa batalha. Ramos está lá dentro.",name)],"native rival did not record exact win and story dialogue")
          trace("COUMARINE_REAL_RIVAL_THREE_KOS_OPENED_FOYER")
        when "R"
          check(gym.ready?,"rematch test requires continued readiness")
          rival_action(scene,row)
          check(LOADED.length==1 && OUTCOMES.length==1 && @dialogue.length==2,"repeat caused second battle or dialogue")
          File.delete(marker)
          trace("COUMARINE_REPEAT_NO_REMATCH")
        when "T"
          check(!gym.ready? && gym.gym_open?,"door did not retain actual previous native win")
          transfer(scene,row)
          trace(row[5]==foyer ? "COUMARINE_REAL_FOYER_ENTRY" : "COUMARINE_REAL_FOYER_RETURN")
          visits+=1
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      gym.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==2 && at==[hill,9,10] && gym.gym_open? && !gym.canopy_open? &&
          !gym.ready? && !gym.plant_open? && !surf.route_open? &&
          Marshal.dump(flags)==won_flags && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && $player.badges==badges && $player.party==[lead],
          "failed native return, unrelated progression, or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record_message(text)
    @dialogue << text
  end

  def self.rival_action(scene,row,seconds=8)
    e=event(row,0)
    check(e.name=="KALOS_COUMARINE_RIVAL" && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosCoumarineGym.rival"]],[0,[]]],"wrong authored rival action")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native rival action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"rival moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native rival action did not settle")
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
